DISCLAIMER_TEXT = (
    "AlphaDesk provides decision-support research, not investment advice. "
    "No output from this app implies or guarantees returns. Every idea carries a "
    "stop-loss, a bear case, and a confidence level rather than a certainty. "
    "Trading is in PAPER mode by default; live order placement must be explicitly "
    "enabled in Settings and can be disabled instantly with the kill switch. "
    "Past performance shown in the Track Record Ledger does not guarantee future results."
)


def get_disclaimer() -> str:
    return DISCLAIMER_TEXT
