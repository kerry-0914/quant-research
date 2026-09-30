# Repository instructions

## Purpose and scope

This repository is a personal quantitative research and algorithmic trading framework, primarily using Python 3.11.

The long-term goals are to:

1. Research quantitative alpha ideas.
2. Backtest strategies using historical data.
3. Validate strategies through out-of-sample testing, walk-forward analysis, and robustness testing.
4. Combine multiple low-correlated strategies into portfolios.
5. Support paper trading.
6. Eventually support live trading.
7. Potentially integrate QuantConnect LEAN for production-grade backtesting and execution.

These goals are a roadmap, not authorization to build them now. Only implement functionality required by the current request.

## Architecture and engineering

The planned areas include data ingestion and processing, feature engineering, alpha and strategy definitions, backtesting, transaction cost and slippage modeling, validation, portfolio construction, paper trading, live execution, logging, and monitoring.

- Keep modules small and responsibilities clearly separated.
- Prefer simple implementations over unnecessary abstractions.
- Do not create infrastructure before it is needed.
- Create modules only when required by the current development step. Do not scaffold files or folders merely because they appear in the planned architecture.
- Separate research logic from execution logic.
- Strategy logic must not directly call broker or exchange APIs.
- Keep dependencies minimal.
- Use type hints for public Python functions where practical.
- Include appropriate tests for new functionality.
- Do not add machine learning, databases, Docker, cloud infrastructure, or live exchange integrations unless explicitly requested.
- Explain why any large architectural change is necessary before making it.

## Data and quantitative research

- Never modify raw market data in place. Store transformations separately.
- Avoid look-ahead bias and data leakage throughout data processing, feature engineering, research, and validation.
- Clearly distinguish features, alpha signals, positions, orders, and fills.
- Never use future information when generating a historical signal. Use only information available at the signal timestamp.
- Be explicit about signal timestamps and execution timestamps, including when data becomes available and when a resulting order can execute.
- Explicitly model transaction fees and slippage in realistic backtests.
- Calculate performance metrics from net returns after applicable trading costs.
- Preserve reproducibility of experiments by recording relevant data versions, configuration, parameters, code versions, and random seeds when applicable.
- Use out-of-sample testing, walk-forward analysis, and robustness testing as appropriate to validate strategies.
- Do not optimize parameters using the final out-of-sample period. Keep that period reserved for final evaluation.

## Trading safety and secrets

- Live trading functionality must never be enabled by default.
- Implement and test paper trading before live trading.
- Keep risk controls separate from alpha logic.
- Execution failures must fail safely.
- Never commit API keys or secrets to Git.
- Obtain secrets from environment variables or an external secrets mechanism.

## Development workflow

1. Understand the requested change and its scope.
2. Identify the smallest module that should change.
3. Implement the smallest working version.
4. Add or update appropriate tests.
5. Run relevant tests and report any checks that could not be run.
6. Summarize what changed and why, including validation results and any material limitations.

For documentation-only changes, review the documentation without creating code or test infrastructure solely to validate it.

## Initial repository setup

The initial setup task is limited to creating this root `AGENTS.md`. Do not create `pyproject.toml`, source folders, tests, data folders, or trading code as part of that task. Future development must follow the scope of subsequent explicit requests.
