import argparse
import copy
import yaml

from DataTypes.login_types import LogInData
from BusinessLogic.example_logic.interfaces import *
# Both modules name their entry class LogicVwapPiercingOptionsInterface, so a star import of the
# second silently rebinds the first -- which is how "vwap_piercing_options" ended up resolving to
# the _buy class, leaving the VWAPPiercingOptions sheet with nothing to write. Import explicitly
# under distinct aliases so each --logic name maps to its own strategy.
from BusinessLogic.vwappiercing_options.interfaces import (
    LogicVwapPiercingOptionsInterface as LogicVwapPiercingOptionsSellInterface)
from BusinessLogic.vwap_piercing_option_buy.interfaces import (
    LogicVwapPiercingOptionsInterface as LogicVwapPiercingOptionsBuyInterface)
from BusinessLogic.sd1sd2.interfaces import LogicSD1SD2Interface
from BusinessLogic.TwoReverseCandle.interfaces import LogicTwoReverseCandleInterface
from Utility.nse_utility import *
from BrokerUtility.pal.utility_manager import *
from Utility.quotes_utility import *

LOGIC_REGISTRY = {
    "example": LogicExampleInterface,
    "vwap_piercing_options": LogicVwapPiercingOptionsSellInterface,
    "vwap_piercing_options_buy": LogicVwapPiercingOptionsBuyInterface,
    "sd1sd2": LogicSD1SD2Interface,
    "two_reverse_candle": LogicTwoReverseCandleInterface,
}
INTERVAL_LOGICS = set(LOGIC_REGISTRY) - {"example"}

LOGIN_YAML_FIELDS = {
    "broker": ("broker",),
    "user_id": ("user_id", "user_name"),
    "password": ("password", "pin"),
    "api_key": ("api_key", "client_id"),
    "api_secret_key": ("api_secret_key", "secret_id"),
    "phone_no": ("phone_no",),
    "totp_key": ("totp_key", "totp"),
}


def load_login_yaml(path):
    try:
        with open(path, encoding="utf-8") as login_file:
            config = yaml.safe_load(login_file)
    except OSError as exc:
        raise ValueError(f"could not read login YAML file '{path}': {exc}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid login YAML file '{path}': {exc}") from exc

    if not isinstance(config, dict):
        raise ValueError("login YAML must contain a mapping of login fields")

    values = {}
    for field, aliases in LOGIN_YAML_FIELDS.items():
        value = next((config[key] for key in aliases if key in config), "")
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError(f"login YAML field '{field}' must be a string or integer")
        values[field] = str(value)

    for field in ("broker", "user_id"):
        if not values[field].strip():
            raise ValueError(f"login YAML is missing required field '{field}'")

    return LogInData(**values)


def str_to_bool(value):
    if value.lower() in ("true", "1", "yes"):
        return True
    if value.lower() in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError(f"expected true or false, got '{value}'")

def valid_date(value):
    from datetime import datetime
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected date as YYYY-MM-DD, got '{value}'")
    return value

def positive_int(value):
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a positive integer") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return parsed


def interval_override(value):
    if "=" not in value:
        return None, positive_int(value)
    logic_name, interval = value.split("=", 1)
    if not logic_name:
        raise argparse.ArgumentTypeError("expected --interval LOGIC=MINUTES")
    return logic_name, positive_int(interval)


def wait_for_logic_interfaces(logic_interfaces, quotes_utility):
    try:
        for logic_interface in logic_interfaces:
            logic_interface.wait_for_completion()
            logic_interface.force_close_open_trade()
    finally:
        quotes_utility.stop()
        quotes_utility.get_thread_info().join()

def validate_arguments(args=None):
    parser = argparse.ArgumentParser(description="Demo script with named args")

    parser.add_argument("--userinterface", type=str, choices=("gsheet",), default=False,
                        help="Optional Google Sheets interface (disabled by default; trade output only)")
    parser.add_argument("--key", type=str,
                        help="Service-account JSON path; required only when Google Sheets is enabled")
    parser.add_argument("--login-yaml", "--login-config", dest="login_yaml",
                        required=True, help="Required path to YAML file containing broker login data")
    parser.add_argument("--logic", type=str, nargs="+", default=["example"], choices=LOGIC_REGISTRY,
                        help=f"Business logic to run {list(LOGIC_REGISTRY.keys())}")
    parser.add_argument("--interval", type=interval_override, action="append", default=[],
                        metavar="LOGIC=MINUTES",
                        help="Candle interval override in minutes for a logic; repeat for "
                             "different logics (default: each strategy's config)")
    parser.add_argument("--test_mode", type=str_to_bool, default=False,
                        help="true/false (default false). When true, --date is required and the logic "
                             "runs against that date's candles instead of today's")
    parser.add_argument("--log-to-gsheet", type=str_to_bool, default=False,
                        help="true/false (default false). When true, requires --key and enables trade-output writes")
    parser.add_argument("--date", type=valid_date,
                        help="Trading date YYYY-MM-DD to use when --test_mode is true")
    parser.add_argument("--test-option-symbol",
                        help="Pin this CE/PE contract for its option type during a test-mode replay")
    parser.add_argument("--manual-kite-login", action="store_true",
                        help="Print Kite login URL and prompt for the redirect URL instead of using Selenium")
    parser.add_argument("--candle-data-source", "--candle-source", dest="candle_source",
                        choices=("websocket", "broker"), default="broker",
                        help="Candle data source: websocket ticks or broker interface (default: broker)")
    parser.add_argument("--quote-data-source", "--quote-source", dest="quote_source",
                        choices=("websocket", "broker"), default="broker",
                        help="Quote data source: websocket ticks or broker interface (default: broker)")
    args = parser.parse_args(args)
    args.interval_overrides = {}
    unqualified_intervals = []
    for logic_name, interval in args.interval:
        if logic_name is None:
            unqualified_intervals.append(interval)
            continue
        if logic_name not in LOGIC_REGISTRY:
            parser.error(f"--interval refers to unknown logic '{logic_name}'")
        if logic_name not in args.logic:
            parser.error(f"--interval for '{logic_name}' requires it in --logic")
        if logic_name not in INTERVAL_LOGICS:
            parser.error(f"--interval cannot be used with logic '{logic_name}'")
        existing = args.interval_overrides.setdefault(logic_name, [])
        if interval not in existing:
            existing.append(interval)
    if unqualified_intervals:
        if len(args.logic) != 1:
            parser.error("an unnamed --interval requires exactly one --logic; use --interval LOGIC=MINUTES")
        logic_name = args.logic[0]
        if logic_name not in INTERVAL_LOGICS:
            parser.error(f"--interval cannot be used with logic '{logic_name}'")
        if logic_name in args.interval_overrides:
            parser.error(f"do not mix unnamed and named --interval values for '{logic_name}'")
        args.interval_overrides[logic_name] = list(dict.fromkeys(unqualified_intervals))
    else:
        args.interval = None
    for logic_name, intervals in list(args.interval_overrides.items()):
        if len(intervals) == 1:
            args.interval_overrides[logic_name] = intervals[0]
    if len(args.logic) == 1:
        args.interval = args.interval_overrides.get(args.logic[0])
    if (args.userinterface == "gsheet" or args.log_to_gsheet) and not args.key:
        parser.error("--key is required when the Google Sheets interface or trade-output logging is enabled")
    try:
        args.login_data = load_login_yaml(args.login_yaml)
    except ValueError as exc:
        parser.error(str(exc))
    if args.test_mode and not args.date:
        parser.error("--date YYYY-MM-DD is required when --test_mode is true")
    if args.test_option_symbol is not None:
        if not args.test_mode:
            parser.error("--test-option-symbol can only be used with --test_mode true")
        args.test_option_symbol = args.test_option_symbol.strip().upper()
        if not args.test_option_symbol or not args.test_option_symbol.endswith(("CE", "PE")):
            parser.error("--test-option-symbol must be a non-empty contract symbol ending in CE or PE")
    if not args.test_mode:
        args.date = None
    print(args.userinterface, args.key, args.logic, "intervals:", args.interval_overrides,
          "test_mode:", args.test_mode, "date:", args.date,
          "log_to_gsheet:", args.log_to_gsheet)
    print("QuoteUtility sources: candles=", args.candle_source, "quotes=", args.quote_source)
    return args

if __name__ == "__main__":

    args = validate_arguments()
    #construct nse utility
    obj_nse_utility = nse_utitlity()
    obj_broker_utitility_manager:utility_manager = utility_manager(
        manual_kite_login=args.manual_kite_login)

    logic_interfaces = []
    logic_types = set()
    obj_quotes_utility: QuoteUtility = QuoteUtility(
        candle_source=args.candle_source, quote_source=args.quote_source,
        test_mode=args.test_mode)
    for logic_name in args.logic:
        logic_type = LOGIC_REGISTRY[logic_name]
        interval_override = args.interval_overrides.get(logic_name)
        intervals = interval_override if isinstance(interval_override, list) else [interval_override]
        for interval in intervals:
            obj_logic_interface = logic_type()
            logic_args = copy.copy(args)
            logic_args.interval = interval
            obj_logic_interface.create(logic_args, obj_broker_utitility_manager, obj_quotes_utility)
            logic_interfaces.append(obj_logic_interface)

    # All logics share one quote poller and broker utility.
    if logic_interfaces:
        obj_quotes_utility.set_trade_utility(logic_interfaces[0].get_broker_utility())

    print("Calling wait for completion")
    wait_for_logic_interfaces(logic_interfaces, obj_quotes_utility)
    print("Exiting from main")
