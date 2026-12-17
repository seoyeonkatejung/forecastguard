"""Reproducible preparation, analysis and bounded experiments from a terminal."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .data import prepare
from .workspace import Workspace
from .protocol import make_protocol, examples, series_for
from .analysis import analyze, origin_view, analysis_key
from .evaluation import replay
from .experiments import run_mc,run_bootstrap


def main() -> None:
    """Use the same code paths as Streamlit; fail visibly on invalid input."""
    parser=argparse.ArgumentParser(description='ForecastGuard local analysis')
    parser.add_argument('command',choices=['prepare','analyze','monte-carlo','bootstrap-policy'])
    parser.add_argument('--workspace',default='workspaces/default')
    parser.add_argument('--source')
    parser.add_argument('--product')
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--clean',action='store_true')
    parser.add_argument('--drop-zero-price',action='store_true')
    parser.add_argument('--market',default='United Kingdom')
    parser.add_argument('--currency',default='GBP')
    parser.add_argument('--origin')
    parser.add_argument('--seed',type=int,default=615)
    parser.add_argument('--overage-cost',type=float,default=1.)
    parser.add_argument('--underage-cost',type=float,default=3.)
    args=parser.parse_args()
    w=Workspace(args.workspace)
    try:
        if args.command=='prepare':
            if not args.source:
                raise ValueError('prepare requires --source PATH')
            source=Path(args.source)
            content=source.read_bytes()
            data=prepare(content,source.name,{'clean':args.clean,'drop_negative':True,'drop_cancel':True,
                'drop_zero_price':args.drop_zero_price,'market':args.market,'currency':args.currency,
                'timezone':'Europe/London' if args.market=='United Kingdom' else 'dataset local civil dates',
                'exclude_service_codes':args.market=='United Kingdom'})
            w.prepare(data,content,source.name)
            print(json.dumps(data.metadata,indent=2))
            return
        data=w.load_data()
        if data is None:
            raise ValueError('Prepare a dataset first')
        protocol=make_protocol(data.metadata)
        products=examples(data.daily,protocol) if args.demo else [args.product]
        if not products or products==[None]:
            raise ValueError('Use --product CODE or --demo')
        for product in products:
            if args.command=='analyze':
                result,cached=analyze(data,w,product)
            else:
                result=w.load_result(analysis_key(data,product,protocol))
                cached=True
                if result is None:
                    raise ValueError('Run analyze for this product first; experiments never fit models silently')
            if args.command=='analyze':
                print(json.dumps({'product':product,'cached':cached,'status':result['status'],
                    'winner':result['winner'],'solver':result.get('solver'),'metrics':result.get('point_metrics'),
                    'profile':protocol['profile'],'model_basis':result.get('model_basis'),'baseline':result.get('baseline'),
                    'preview_metrics':result.get('preview_metrics'),
                    'runtime_seconds':result.get('runtime_seconds'),'reason':result.get('reason')}))
            elif result['status']=='complete':
                if protocol['profile']=='short':
                    raise ValueError('Short-history mode provides point forecasts only; inventory experiments need the full evaluation workflow')
                y=series_for(data.daily,product,protocol)
                if args.command=='monte-carlo':
                    origin=args.origin or protocol['demo_origin']
                    view=origin_view(result,y,origin)
                    if view['status']!='ok' or view['support']['status']!='ok':
                        raise ValueError('No supported predictive distribution for this origin')
                    experiment=run_mc(w,result,origin,view['support'],view['benchmark'],args.overage_cost,args.underage_cost,args.seed)
                else:
                    policies=replay(result,y,args.overage_cost,args.underage_cost)
                    experiment=run_bootstrap(w,result,policies,args.overage_cost,args.underage_cost,args.seed)
                print(json.dumps({'product':product,'experiment_status':experiment['status'],'reason':experiment.get('reason'),'key':experiment.get('key')}))
    except (ValueError,OSError) as exc:
        parser.exit(1,f'ForecastGuard: {exc}\n')


if __name__=='__main__':
    main()
