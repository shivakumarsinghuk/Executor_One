# Executor One

## Running `executor.py`

Run the commands from the repository root, the folder containing `executor.py`:

```bash
cd /Users/roopasingh/Desktop/Shiva/PythonAlgo/repo/Executor_One
```

### Run one logic

```bash
python3 executor.py \
  --login-yaml /path/to/broker_login.yml \
  --logic vwap_piercing_options_buy
```

The equivalent logic name `vwap_piercing_options` is also supported.

### Run multiple logics

Pass multiple logic names after one `--logic` option:

```bash
python3 executor.py \
  --login-yaml /path/to/broker_login.yml \
  --logic vwap_piercing_options vwap_piercing_options_buy
```

All selected logics share one market-data utility. The executor shuts it down
after every selected logic has completed.

### Available logic names

- `example`
- `vwap_piercing_options`
- `vwap_piercing_options_buy`

### Arguments

- `--userinterface`: Optional Google Sheets interface (`gsheet`); disabled by default.
- `--key`: Service-account JSON path. Required when `--userinterface gsheet` or
  `--log-to-gsheet true` is selected.
- `--login-yaml`: Required path to the YAML file containing broker login credentials. Broker credentials are never read from Google Sheets.
- `--logic`: One or more registered logic names.
- `--interval`: Optional candle interval override in minutes for `two_reverse_candle`; must be positive.
  When omitted, that strategy uses `Config/strategy_config.json`.
- `--log-to-gsheet`: Enable or disable trade-output writes to Google Sheets (`true`/`false`; default: `false`).
  Other strategy runtime settings come from each strategy's `Config/strategy_config.json`.

To see all options:

```bash
python3 executor.py --help
```

To enable trade-output writes to Google Sheets:

```bash
python3 executor.py \
  --userinterface gsheet \
  --key ../bankniftyorb-2b0a4e15319b.json \
  --login-yaml /path/to/broker_login.yml \
  --logic vwap_piercing_options_buy \
  --log-to-gsheet true
```
