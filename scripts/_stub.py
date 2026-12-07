"""Shared helper for script stubs that are not implemented yet."""
import argparse
import sys


def stub(doc: str, checklist_id: str) -> int:
    parser = argparse.ArgumentParser(description=doc)
    parser.parse_args()
    print(f"not implemented yet ({checklist_id})", file=sys.stderr)
    return 2
