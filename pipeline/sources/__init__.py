"""Source adapters, in the order they run."""

MODULES: list[str] = [
    "wdi",
    "wgi",
    "weo",
    "rbi_hbs",
    "rbi_subscription",
    "rbi_states_wages",
    "rbi_states_health",
    "orgi_srs",  # needs rbi_states_health
    "mospi_cpi",
    "mospi_current_pulse",
    "mospi_cpi_2024",
    "mospi_cpi_weights",
    "hces_api",
    "mospi_nas",  # needs rbi_hbs
    "mospi_gdp",
    "budget_cga",
    "gst",
    "nfhs",
    "nha",
    "health_infra",
    "nrega",
    "plfs_api",
    "phase5",
    "plfs_summary",  # needs phase5
    "phase6_context",
]
