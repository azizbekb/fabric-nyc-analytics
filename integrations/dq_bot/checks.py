"""Great Expectations suites from config/dq_suites.json, validated on data read from the Fabric SQL endpoint."""
import great_expectations as gx

from integrations import fabric_sql
from integrations.settings import ROOT, load_config, load_json

CFG = load_config()
DQ = CFG["integrations"]["dq"]
SUITES = load_json(DQ["suites_path"])


def config_value(path, cfg):
    """'$taxi.quality.max_fare_usd' -> the value at that path in sources.json."""
    value = cfg
    for key in path.lstrip("$").split("."):
        value = value[key]
    return value


def resolve(kwargs, cfg):
    return {k: config_value(v, cfg) if isinstance(v, str) and v.startswith("$") else v for k, v in kwargs.items()}


def build_suite(name, spec, cfg):
    suite = gx.ExpectationSuite(name=name)
    for e in spec["expectations"]:
        suite.add_expectation(getattr(gx.expectations, e["type"])(**resolve(e["kwargs"], cfg)))
    return suite


def validate(name, df, spec, cfg):
    context = gx.get_context(mode="ephemeral")
    batch = (context.data_sources.add_pandas(name).add_dataframe_asset(name)
             .add_batch_definition_whole_dataframe(name).get_batch(batch_parameters={"dataframe": df}))
    return batch.validate(build_suite(name, spec, cfg))


def to_rows(suite, result):
    """Flatten a GX suite result into plain dicts: one per expectation."""
    return [{
        "suite": suite,
        "expectation": r.expectation_config.type,
        "column": r.expectation_config.kwargs.get("column") or r.expectation_config.kwargs.get("column_list")
                  or r.expectation_config.kwargs.get("column_A"),
        "success": r.success,
        "observed": r.result.get("observed_value"),
        "unexpected_count": r.result.get("unexpected_count"),
        "element_count": r.result.get("element_count"),
        "examples": r.result.get("partial_unexpected_list", [])[:3],
        "error": r.exception_info.get("exception_message") if r.exception_info.get("raised_exception") else None,
    } for r in result.results]


def read_suite_data(name):
    return fabric_sql.query((ROOT / DQ["queries_folder"] / f"{name}.sql").read_text())


def run(names):
    rows = []
    for name in names:
        rows += to_rows(name, validate(name, read_suite_data(name), SUITES[name], CFG))
    return rows
