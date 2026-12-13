"""rodlift's pressure-gradient methods against the measured pressures of flowing wells."""

#: The rodlift that the results were computed with: the commit of pyproject.toml.
RODLIFT_COMMIT = "8bc53edd782e1734c11c43236435b915b80d29af"

#: The pressure-gradient methods of rodlift, in the order of its ``CorrelationMethod``.
METHODS: tuple[str, ...] = (
    "poettmann_carpenter",
    "baxendell_thomas",
    "fancher_brown",
    "hagedorn_brown",
    "hagedorn_brown_modified",
    "beggs_brill",
    "beggs_brill_palmer",
    "orkiszewski",
    "orkiszewski_modified",
    "duns_ros",
    "chierici",
    "aziz_govier_fogarasi",
    "pearson",
    "mukherjee_brill",
    "hasan_kabir",
    "dukler",
    "dukler_eaton",
    "dukler_hughmark",
    "dukler_minami",
    "eaton",
    "lockhart_martinelli",
    "olujic",
    "guzhov",
    "yocum",
    "oliemans",
)
