"""Command-line interface: `rp-saturncheck readiness <node-address>`."""

import argparse
import json
import sys

from .readiness import build_report, render_markdown
from .resolver import NETWORKS
from .rpc import FixtureRpcClient, RpcClient


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="rp-saturncheck",
        description="Read-only Saturn-era Rocket Pool node readiness reports.")
    sub = parser.add_subparsers(dest="command", required=True)

    readiness = sub.add_parser(
        "readiness", help="Build a node readiness report (JSON + Markdown)")
    readiness.add_argument("node", help="Node operator address (0x...)")
    readiness.add_argument("--network", choices=sorted(NETWORKS), default="mainnet")
    readiness.add_argument("--rpc", default=None,
                           help="JSON-RPC endpoint (default: public endpoint)")
    readiness.add_argument("--block", type=int, default=None,
                           help="Pin reads to this block number")
    readiness.add_argument("--out", default=None,
                           help="Write JSON report to this path (default: stdout)")
    readiness.add_argument("--markdown", default=None,
                           help="Write Markdown report to this path")
    readiness.add_argument("--fixture", default=None,
                           help="Replay a recorded fixture instead of live RPC")
    readiness.add_argument("--record", default=None,
                           help="Record live RPC responses to this fixture path")

    args = parser.parse_args(argv)

    if args.fixture:
        rpc = FixtureRpcClient(args.fixture)
        block = rpc.block_number()
    else:
        rpc = RpcClient(args.rpc or NETWORKS[args.network]["default_rpc"])
        block = args.block if args.block is not None else rpc.block_number()
        if args.record:
            rpc.start_recording(path=args.record, block=block,
                                note=f"readiness report for {args.node} on {args.network}")

    report = build_report(rpc, args.network, args.node, block=block)

    if args.record:
        rpc.save_recording(args.record, block,
                           note=f"readiness report for {args.node} on {args.network}")

    payload = json.dumps(report, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(payload + "\n")
    else:
        print(payload)
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as handle:
            handle.write(render_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
