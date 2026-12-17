"""File-backed DuckDB snapshots and atomic local workspace/result persistence."""
from __future__ import annotations
import hashlib
import io
import json
import uuid
import zipfile
from pathlib import Path
import duckdb
import pandas as pd
from .common import atomic_json, now, plain
from .data import PreparedData


class Workspace:
    """A user's local workspace; never delete or reset data during recovery."""
    def __init__(self, path: str | Path):
        self.path=Path(path).expanduser().resolve()
        self.manifest=self.path/'workspace.json'
        if self.manifest.exists():
            try:
                self.state=json.loads(self.manifest.read_text())
            except (OSError,json.JSONDecodeError) as exc:
                raise ValueError('Workspace manifest is unreadable. Restore a backup or open another workspace; existing files were preserved.') from exc
            if self.state.get('schema_version')!=1:
                raise ValueError('Unsupported workspace version. Use the matching app version or restore a backup.')
        else:
            self.state={'schema_version':1,'name':self.path.name,'snapshot_id':None,'runs':{},'experiments':{},'choices':{},'last_saved':None}

    def save(self, choices: dict | None=None) -> None:
        """Commit only valid working choices; pointer replacement is the final write."""
        if choices is not None:
            self.state['choices']=plain(choices)
        self.state['last_saved']=now()
        atomic_json(self.manifest,self.state)

    def prepare(self, data: PreparedData, source: bytes, source_name: str) -> None:
        """Create an immutable source/snapshot; retain old snapshots and last complete manifest."""
        self.path.mkdir(parents=True,exist_ok=True)
        raw=self.path/'raw'/f'{data.metadata["source_sha256"]}{Path(source_name).suffix.lower()}'
        raw.parent.mkdir(exist_ok=True)
        if not raw.exists():
            raw.write_bytes(source)
        daily=data.daily.copy()
        daily['snapshot_id']=data.metadata['snapshot_id']
        catalog=data.catalog.copy()
        catalog['snapshot_id']=data.metadata['snapshot_id']
        with duckdb.connect(str(self.path/'sales.duckdb')) as con:
            con.execute('BEGIN TRANSACTION')
            con.execute('CREATE TABLE IF NOT EXISTS snapshots (snapshot_id VARCHAR PRIMARY KEY, metadata VARCHAR)')
            con.register('daily_input',daily)
            con.register('catalog_input',catalog)
            con.execute('CREATE TABLE IF NOT EXISTS daily_sales AS SELECT * FROM daily_input WHERE FALSE')
            con.execute('CREATE TABLE IF NOT EXISTS catalog AS SELECT * FROM catalog_input WHERE FALSE')
            exists=con.execute('SELECT COUNT(*) FROM snapshots WHERE snapshot_id=?',[data.metadata['snapshot_id']]).fetchone()[0]
            if not exists:
                con.execute('INSERT INTO daily_sales SELECT * FROM daily_input')
                con.execute('INSERT INTO catalog SELECT * FROM catalog_input')
                con.execute('INSERT INTO snapshots VALUES (?,?)',[data.metadata['snapshot_id'],json.dumps(plain(data.metadata))])
            con.execute('COMMIT')
        self.state['snapshot_id']=data.metadata['snapshot_id']
        self.state['choices']={}
        self.save()

    def load_data(self) -> PreparedData | None:
        """Reopen prepared aggregates without rereading the external source file."""
        snapshot=self.state.get('snapshot_id')
        if snapshot is None:
            return None
        if not (self.path/'sales.duckdb').exists():
            raise ValueError('Prepared database is missing. Restore the whole workspace backup; the manifest was preserved.')
        try:
            with duckdb.connect(str(self.path/'sales.duckdb'),read_only=True) as con:
                row=con.execute('SELECT metadata FROM snapshots WHERE snapshot_id=?',[snapshot]).fetchone()
                if row is None:
                    raise ValueError('Saved dataset snapshot is missing from the database.')
                daily=con.execute('SELECT product,day,units,source_row_count FROM daily_sales WHERE snapshot_id=? ORDER BY product,day',[snapshot]).df()
                catalog=con.execute('SELECT product,description,merchandise_supported FROM catalog WHERE snapshot_id=? ORDER BY product',[snapshot]).df()
        except duckdb.Error as exc:
            raise ValueError('Cannot read this workspace database. Close another writer or restore a backup; no data were reset.') from exc
        daily['day']=pd.to_datetime(daily.day)
        return PreparedData(daily,catalog,json.loads(row[0]))

    def freeze(self, key: str, selection: dict) -> None:
        """Persist optimizer/protocol/structure choice before the final-test loop starts."""
        atomic_json(self.path/'pending'/f'{key}.json',selection)

    def load_result(self,key: str) -> dict | None:
        """Reject stale, missing or tampered bundles instead of presenting them as current."""
        relative=self.state['runs'].get(key)
        if relative is None:
            return None
        folder=self.path/relative
        try:
            manifest=json.loads((folder/'manifest.json').read_text())
            body=(folder/'result.json').read_bytes()
            if manifest['status']!='complete' or hashlib.sha256(body).hexdigest()!=manifest['result_sha256']:
                raise ValueError('Saved result checksum/completion check failed')
            result=json.loads(body)
            if result['snapshot_id']!=self.state['snapshot_id'] or result['cache_key']!=key:
                raise ValueError('Saved result does not belong to this dataset/configuration')
            return result
        except (OSError,KeyError,json.JSONDecodeError) as exc:
            raise ValueError('Saved result bundle is missing or damaged. Preserve it and explicitly recompute the analysis.') from exc

    def save_result(self,key: str,result: dict) -> None:
        """Write a new complete bundle, then atomically point the workspace at it."""
        folder=self.path/'runs'/uuid.uuid4().hex
        atomic_json(folder/'result.json',result)
        atomic_json(folder/'manifest.json',{'status':'complete','cache_key':key,'created':now(),
            'result_sha256':hashlib.sha256((folder/'result.json').read_bytes()).hexdigest()})
        self.state['runs'][key]=str(folder.relative_to(self.path))
        self.save()

    def save_experiment(self,key: str,data: dict) -> dict:
        """Keep Monte Carlo/bootstrap configuration and results separate from primary fits."""
        folder=self.path/'experiments'/uuid.uuid4().hex
        atomic_json(folder/'result.json',data)
        body=(folder/'result.json').read_bytes()
        atomic_json(folder/'manifest.json',{'status':'complete','sha256':hashlib.sha256(body).hexdigest(),'key':key})
        self.state['experiments'][key]=str(folder.relative_to(self.path))
        self.save()
        return data

    def load_experiment(self,key: str) -> dict | None:
        """Reload an independently versioned completed experiment, with integrity checking."""
        relative=self.state['experiments'].get(key)
        if relative is None:
            return None
        folder=self.path/relative
        try:
            body=(folder/'result.json').read_bytes()
            manifest=json.loads((folder/'manifest.json').read_text())
            if manifest['status']!='complete' or manifest['sha256']!=hashlib.sha256(body).hexdigest():
                raise ValueError('Experiment checksum mismatch')
            return json.loads(body)
        except (OSError,KeyError,json.JSONDecodeError) as exc:
            raise ValueError('Experiment bundle is incomplete. Explicitly rerun; forecasts are unaffected.') from exc


def export_bundle(result: dict, policies: list[dict] | None=None) -> bytes:
    """Download reproducibility records without raw transactions or customer identifiers."""
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('analysis.json',json.dumps(plain(result),indent=2,allow_nan=False))
        for key in ['selection_report','records','point_metrics','distribution_metrics','optimizer_report','monitoring']:
            archive.writestr(f'{key}.csv',pd.DataFrame(result.get(key,[])).to_csv(index=False))
        if policies is not None:
            archive.writestr('policy_outcomes.csv',pd.DataFrame(policies).to_csv(index=False))
    return buffer.getvalue()
