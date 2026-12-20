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
  --logic vwap_piercing_options vwap_piercing_options_buy \
  --interval vwap_piercing_options=5 \
  --interval vwap_piercing_options_buy=15
```

All selected logics share one market-data utility. The executor shuts it down
after every selected logic has completed.

### Available logic names

- `example`
- `vwap_piercing_options`
- `vwap_piercing_options_buy`
- `sd1sd2`
- `two_reverse_candle`

### Arguments

- `--userinterface`: Optional Google Sheets interface (`gsheet`); disabled by default.
- `--key`: Service-account JSON path. Required when `--userinterface gsheet` or
  `--log-to-gsheet true` is selected.
- `--login-yaml`: Required path to the YAML file containing broker login credentials. Broker credentials are never read from Google Sheets.
- `--logic`: One or more registered logic names.
- `--interval LOGIC=MINUTES`: Optional, repeatable candle interval override for each selected
  strategy; values must be positive. For example, `--interval sd1sd2=5 --interval
  two_reverse_candle=15`. Repeat the same named logic to run multiple intervals, such as
  `--interval sd1sd2=5 --interval sd1sd2=10`, or repeat an unnamed interval with one selected
  logic: `--interval 5 --interval 10`. When omitted for a strategy, its `Config/strategy_config.json` value
  is used. The existing unnamed form (`--interval 10`) remains supported when running one logic.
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
