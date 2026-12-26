"""Run with python -m demos.demo_citations from the project root."""
from demos.runner import run_demo


if __name__ == "__main__":
    from modules.citations.ui import CitationFrame

    run_demo(CitationFrame, "Citations & Bibliography")
