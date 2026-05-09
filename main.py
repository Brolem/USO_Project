"""CLI entry point for the engineered utility system optimization package."""

from uso_model import optimize_model, print_results


def main() -> None:
    artifacts = optimize_model()
    print_results(artifacts)


if __name__ == "__main__":
    main()
