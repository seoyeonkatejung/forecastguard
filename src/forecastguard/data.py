"""Optional source cleaning, mandatory target validation, and DuckDB aggregation."""
from __future__ import annotations
import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from .common import hash_object, plain

ALIASES = {
    'product': ['StockCode', 'product_id', 'ProductID', 'sku', 'SKU', 'product'],
    'stamp': ['InvoiceDate', 'date', 'Date', 'timestamp', 'sales_date'],
    'quantity': ['Quantity', 'quantity', 'units', 'Units', 'sales'],
    'invoice': ['Invoice', 'InvoiceNo', 'invoice_id'],
    'country': ['Country', 'country'],
    'price': ['Price', 'UnitPrice', 'price', 'unit_price'],
    'description': ['Description', 'description', 'product_name'],
}
NON_MERCHANDISE = ['POST','DOT','M','D','C2','BANK CHARGES','AMAZONFEE','ADJUST','ADJUST2','TEST001','TEST002','CRUK']
AGGREGATE_SQL = """SELECT product, CAST(stamp AS DATE) AS day,
SUM(quantity)::DOUBLE AS units, COUNT(*)::BIGINT AS source_row_count
FROM positive_sales GROUP BY product, CAST(stamp AS DATE) ORDER BY product, day"""


@dataclass
class PreparedData:
    """Prepared aggregate data and provenance, with no customer identifiers."""
    daily: pd.DataFrame
    catalog: pd.DataFrame
    metadata: dict
    cleaned: pd.DataFrame | None = None


def load_frame(content: bytes, name: str) -> pd.DataFrame:
    """Read CSV or one worksheet; exact matching cross-sheet overlap is reconciled."""
    suffix = Path(name).suffix.lower()
    if suffix == '.csv':
        return pd.read_csv(io.BytesIO(content), dtype=str)
    if suffix not in ['.xlsx', '.xlsm']:
        raise ValueError('Use a CSV or .xlsx file. No executable files are accepted.')
    frames, audits = [], []
    with pd.ExcelFile(io.BytesIO(content), engine='openpyxl') as book:
        for sheet in book.sheet_names:
            frame = pd.read_excel(book, sheet_name=sheet, dtype=str)
            date_col = next((c for c in ALIASES['stamp'] if c in frame), None)
            if date_col is None:
                raise ValueError(f'{sheet}: no date column found')
            times = pd.to_datetime(frame[date_col], errors='coerce', format='mixed')
            # Verify duplicate multiplicities on all original columns, not invoice identifiers alone.
            hashes = pd.util.hash_pandas_object(frame, index=False)
            keep = pd.Series(True, index=frame.index)
            for previous, previous_times, previous_hashes in frames:
                lo, hi = max(times.min(), previous_times.min()), min(times.max(), previous_times.max())
                if lo <= hi:
                    left = hashes.loc[times.between(lo, hi)].value_counts().sort_index()
                    right = previous_hashes.loc[previous_times.between(lo, hi)].value_counts().sort_index()
                    if not left.equals(right):
                        raise ValueError('Overlapping Excel sheets disagree. Resolve source duplication before analysis.')
                    keep &= ~times.between(lo, hi)
            audits.append({'sheet': sheet, 'rows': len(frame), 'verified_overlap_removed': int((~keep).sum())})
            frames.append((frame.loc[keep], times.loc[keep], hashes.loc[keep]))
    result = pd.concat([f[0] for f in frames], ignore_index=True)
    result.attrs['sheet_audit'] = audits
    return result


def normalize(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Map known aliases, rejecting ambiguous schemas rather than guessing a target."""
    mapping = {}
    for target, aliases in ALIASES.items():
        matches = [c for c in aliases if c in frame.columns]
        if len(matches) > 1:
            raise ValueError(f'Ambiguous {target} columns: {matches}. Keep one or rename your columns.')
        if matches:
            mapping[matches[0]] = target
        elif target in ['product', 'stamp', 'quantity']:
            raise ValueError(f'Missing {target}. Accepted names: {", ".join(aliases)}')
    result = frame.rename(columns=mapping).copy()
    for col, default in [('invoice', ''), ('country', 'Unspecified'), ('price', np.nan), ('description', '')]:
        if col not in result:
            result[col] = default
    for col in ['product', 'invoice', 'country', 'description']:
        result[col] = result[col].astype('string').str.strip()
    result['stamp'] = pd.to_datetime(result.stamp, format='mixed', errors='coerce')
    if not pd.api.types.is_datetime64_any_dtype(result.stamp):
        raise ValueError('Mixed timezones are unsupported. Convert dates to one local business timezone first.')
    if result.stamp.dt.tz is not None:
        result['stamp'] = result.stamp.dt.tz_localize(None)
    result['quantity'] = pd.to_numeric(result.quantity, errors='coerce')
    result['price'] = pd.to_numeric(result.price, errors='coerce')
    return result, mapping


def prepare(content: bytes, name: str, settings: dict | None = None) -> PreparedData:
    """Apply requested cleaning, then construct a valid positive product-unit target."""
    settings = settings or {}
    original = load_frame(content, name)
    data, mapping = normalize(original)
    valid_dates = data.stamp.dropna()
    if valid_dates.empty:
        raise ValueError('No valid transaction dates. Use ISO dates such as 2024-01-31.')
    source_rows = len(data)
    coverage_start, coverage_end = valid_dates.min().normalize(), valid_dates.max().normalize()
    cleaning = []
    if settings.get('clean', False):
        rules = [
            ('negative_quantities', settings.get('drop_negative', True), data.quantity.lt(0)),
            ('cancellation_invoices', settings.get('drop_cancel', True), data.invoice.str.upper().str.startswith('C', na=False)),
            ('zero_price_rows', settings.get('drop_zero_price', False), data.price.eq(0)),
        ]
        removed = pd.Series(False, index=data.index)
        for reason, enabled, mask in rules:
            matches = mask.fillna(False) & ~removed if enabled else pd.Series(False, index=data.index)
            cleaning.append({'reason': reason, 'rows_removed': int(matches.sum()), 'enabled': bool(enabled)})
            removed |= matches
        data = data.loc[~removed].copy()
    cleaned = data.copy()
    market = settings.get('market', 'United Kingdom')
    country_ok = (data.country.str.casefold().eq(str(market).strip().casefold()).fillna(False)
                  if market != 'All countries' else pd.Series(True, index=data.index))
    valid = (data['product'].notna() & data['product'].ne('') & data.stamp.notna()
             & np.isfinite(data.quantity) & data.quantity.mod(1).eq(0)).fillna(False)
    cancellation = data.invoice.str.upper().str.startswith('C', na=False)
    # The built-in mapping is UK-specific; generic uploads can disable it.
    merchandise = (~data['product'].str.upper().isin(NON_MERCHANDISE)
                   if settings.get('exclude_service_codes', True) else pd.Series(True, index=data.index))
    reasons = np.select([~country_ok, ~valid, cancellation, data.quantity.le(0), ~merchandise],
        ['outside_market','invalid_required_fields','cancellations','nonpositive_quantities','non_merchandise'], default='included')
    positive_sales = data.loc[reasons == 'included']
    if positive_sales.empty:
        raise ValueError('No usable positive product sales remain for this market. Check country scope and columns.')
    with duckdb.connect() as con:
        con.register('positive_sales', positive_sales)
        daily = con.execute(AGGREGATE_SQL).df()
    daily['day'] = pd.to_datetime(daily.day)
    assert np.isclose(daily.units.sum(), positive_sales.quantity.sum())
    counts = pd.Series(reasons).value_counts().to_dict()
    assert sum(counts.values()) + sum(row['rows_removed'] for row in cleaning) == source_rows
    catalog = data.loc[country_ok & data['product'].notna()].groupby('product', sort=True).agg(description=('description', 'first')).reset_index()
    sold = set(daily['product'])
    catalog['merchandise_supported'] = catalog['product'].isin(sold)
    fingerprint = hashlib.sha256(content).hexdigest()
    metadata = {
        'snapshot_id': hash_object({'source': fingerprint, 'settings': settings, 'preparation_version': 2}),
        'source_sha256': fingerprint, 'source_name': Path(name).name, 'source_rows': source_rows,
        'source_bytes': len(content), 'cleaning': cleaning, 'target_exclusions': counts,
        'included_units': float(daily.units.sum()), 'coverage_start': str(coverage_start.date()),
        'coverage_end': str(coverage_end.date()), 'products': len(catalog), 'settings': settings,
        'mapping': mapping, 'sheet_audit': original.attrs.get('sheet_audit', []),
        'negative_rows_before_target': int(data.quantity.lt(0).sum()),
        'cancellation_rows_before_target': int(cancellation.sum()), 'sql': AGGREGATE_SQL,
        'availability_assumption': 'Absent days after first positive sale are zero under complete recording and offered-and-available assumptions.',
        'cleaning_skipped': not settings.get('clean', False),
    }
    # Download contains only the mapped business fields, never customer IDs or arbitrary source columns.
    safe_cleaned = cleaned[['invoice','product','description','stamp','quantity','price','country']]
    return PreparedData(daily, catalog, plain(metadata), safe_cleaned)
