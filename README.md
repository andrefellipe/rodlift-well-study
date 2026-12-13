# rodlift well study

How close do the 25 pressure-gradient methods of
[rodlift](https://github.com/andrefellipe/rodlift) come to the measured pressures of
flowing oil wells? This repository answers that for two published sets of wells. It uses
rodlift as any user installs it, and anyone can run it again and get the same numbers.

## The wells

Two tables of measured wells, transcribed in [`data/`](data/README.md), with their
sources and how they were checked:

- **Aziz, Govier & Fogarasi (1972), Table 1**: 48 vertical oil wells, of which the paper
  questions four (1, 11, 16 and 48). The other 44 produce 51 to 1,850 bbl/d of oil
  (40 of them less than 80 m³/d), with 30 to 498 m³/m³ of gas, from 3,890 to 12,458 ft
  (1,186 to 3,797 m), in tubing of 1.99 to 2.99 in, with 20 to 2,465 psi at the
  wellhead. The table gives the measured bottom-hole pressure.
- **Chierici, Ciucci & Sclocchi (1974), Tables 1 and 2**: 31 cases of oil wells, of which
  27 flow up the tubing (the other four, up the annulus, are left out). They produce 7 to
  1,092 m³/d of oil of 8.3 to 46 °API, with 22.9 to 404.6 m³/m³ of gas, from 2,150 to
  3,300 m. The tables give the measured pressure drop from the wellhead to the bottom,
  and the oil's measured bubble point, formation volume factor and viscosity.

## What is computed

For each well and each method, `rodlift.traverse.pressure_traverse` integrates the
pressure from the measured wellhead pressure down to the bottom of a vertical pipe of the
well's depth and inside diameter. The fluid is a `rodlift.pvt.BlackOil` of the well's API
gravity, gas gravity, gas-oil ratio and water cut, with rodlift's default correlations;
the temperature is linear from the wellhead to the bottom. The error is that of the
bottom-hole pressure for the wells of Aziz et al., and that of the pressure drop for
those of Chierici et al., as each paper gives its own: (calculated − measured) /
measured.

What the tables do not give is assumed, and each assumption is varied:

- **Aziz et al.** give no gas gravity and no temperature. The base case takes a gas
  gravity of 0.75, 90 °F at the wellhead and 70 °F plus 1.5 °F per 100 ft at the
  bottom; the variations take 0.65 and 0.90, 1.0 and 2.0 °F per 100 ft, and 120 °F at
  the wellhead. The pressures are taken as absolute: the table heads the calculated
  bottom-hole pressure "psia" and gives its error against the measured one. A variation
  takes them as gauge pressures. The water of the five wells that produce some takes
  rodlift's default gravity (1.07).
- **Chierici et al.** give the tubing by its nominal size only. 2⅞ in is taken as 2.441 in
  inside, and 3½ and 5 in at two inside diameters each: 2.750 or 2.992 in, and 4.000 or
  4.408 in. The fluid is not fitted to the measured bubble points, formation volume
  factors and viscosities: [`results/summary.md`](results/summary.md) compares rodlift's
  values with them. The water, 0.5 % or less of the liquid, takes the same default
  gravity.

## Results

Mean error / mean absolute error, %, of each method in the base cases (the smaller
inside diameters for Chierici et al.), sorted by the mean absolute error in the wells of
Aziz et al. A number in brackets is the number of wells in which the method gave a
pressure, where it gave none in some; such a method comes after the others. † marks the
ten methods that were developed for pipelines: rodlift warns, in every well, that a
vertical pipe is outside their range of inclinations. Every table, each variation, the
errors that the papers print for their own methods and the fluids are in
[`results/summary.md`](results/summary.md); each traverse is in the CSV files of
[`results/`](results/).

<!-- results: start -->
| Method | Aziz et al., 44 wells | Aziz et al., 8 wells at 300 psi or less at the wellhead | Chierici et al., 27 wells | Chierici et al., 15 wells under 150 m³/d |
|---|--:|--:|--:|--:|
| `aziz_govier_fogarasi` | −2.5 / 8.4 | −4.2 / 8.3 | −4.2 / 7.1 | −0.6 / 3.7 |
| `pearson` | −2.6 / 8.5 | −5.9 / 10.0 | +1.0 / 5.4 | −1.3 / 4.1 |
| `chierici` | −2.1 / 8.5 | −4.8 / 8.6 | +2.7 / 6.4 | −1.1 / 4.0 |
| `beggs_brill_palmer` | 0.0 / 8.7 | −0.6 / 9.0 | +0.3 / 9.4 | −4.8 / 7.1 |
| `beggs_brill` | +0.9 / 8.9 | +3.2 / 8.9 | +0.1 / 7.5 | −3.9 / 5.5 |
| `hasan_kabir` | −1.4 / 9.1 | −5.0 / 8.9 | +5.4 / 11.1 | −1.4 / 4.1 |
| `dukler_minami` † | −2.9 / 9.1 | −6.9 / 10.8 | +2.0 / 5.5 | −0.4 / 3.6 |
| `eaton` † | −2.1 / 9.3 | −7.3 / 11.5 | +2.1 / 5.1 | +0.6 / 3.6 |
| `dukler_eaton` † | −2.6 / 9.4 | −8.2 / 12.3 | +2.6 / 5.5 | 0.0 / 3.5 |
| `duns_ros` | −6.1 / 10.3 | −11.3 / 14.9 | +1.5 / 6.3 | −2.5 / 4.3 |
| `orkiszewski_modified` | −6.7 / 10.4 | −14.1 / 17.9 | −2.5 / 7.9 | −5.2 / 7.0 |
| `dukler_hughmark` † | −5.9 / 10.4 | −12.4 / 16.2 | +2.3 / 6.5 | −1.7 / 4.3 |
| `orkiszewski` | −7.3 / 10.4 | −14.1 / 17.9 | −5.5 / 9.6 | −5.4 / 7.3 |
| `dukler` † | −4.7 / 10.4 | −10.3 / 14.0 | +3.6 / 5.9 | −0.3 / 3.6 |
| `mukherjee_brill` | −6.6 / 10.6 | −10.8 / 13.6 | −1.3 / 6.6 (26) | −4.4 / 5.4 (14) |
| `poettmann_carpenter` | −10.6 / 12.4 | −12.8 / 14.7 | −9.6 / 10.1 | −7.5 / 8.3 |
| `baxendell_thomas` | −11.4 / 13.4 | −14.4 / 16.3 | −5.0 / 8.6 | −8.3 / 9.0 |
| `hagedorn_brown_modified` | −15.4 / 18.3 | −33.6 / 37.3 | −4.0 / 9.2 | −7.8 / 9.6 |
| `fancher_brown` | −18.7 / 19.9 | −28.9 / 29.6 | −9.4 / 10.2 | −10.2 / 11.0 |
| `olujic` † | −22.3 / 24.0 | −46.3 / 47.0 | −5.4 / 9.4 | −10.0 / 10.8 |
| `lockhart_martinelli` † | −23.1 / 25.1 | −28.2 / 28.7 | −5.7 / 18.2 | −14.8 / 16.8 |
| `oliemans` † | −25.0 / 25.2 | −28.3 / 28.7 | −16.0 / 18.6 | −15.1 / 17.3 |
| `yocum` † | −23.8 / 25.3 | −48.7 / 49.2 | −5.2 / 10.6 | −10.5 / 11.4 |
| `hagedorn_brown` | −40.2 / 41.2 | −60.3 / 60.3 | −18.4 / 21.5 | −26.9 / 26.9 |
| `guzhov` † | −0.8 / 8.4 (34) | +17.6 / 17.6 (1) | −0.5 / 4.4 (25) | +0.4 / 3.4 (13) |
<!-- results: end -->

A negative error is a calculated pressure below the measured one. What the table says:

- **In the wells of Aziz et al.**, `aziz_govier_fogarasi`, `pearson` and `chierici` are
  the closest, by 8.4 to 8.5 % in absolute value; `aziz_govier_fogarasi` is at 8.4 %
  where the paper prints 8.9 % for its own method in the same wells. Which of the first
  few is the closest changes with the assumptions: `chierici`, `beggs_brill_palmer` or
  `pearson` in three of the six variations.
- **`hagedorn_brown_modified` and `hagedorn_brown` are low** in the same wells, by 15.4 %
  and 40.2 % on average, and by 33.6 % and 60.3 % in the 8 wells with 300 psi or less at
  the wellhead.
- **In the wells of Chierici et al.**, `eaton`, `pearson`, `dukler_minami` and
  `dukler_eaton` are the closest, by 5.1 to 5.5 % in absolute value, where the paper
  prints 4.4 % for its own method; three of the four were developed for pipelines. In
  the 15 wells under 150 m³/d, ten of the methods that give a pressure in all of them
  are within 3.5 to 4.3 %, and `hagedorn_brown_modified` is at 9.6 %.
- **`guzhov` stops outside its domain** in 10 of the 44 wells of Aziz et al. and 2 of
  the 27 of Chierici et al.; its means are over the others only.

## What it does not show

- **The wells are few, and alike.** 71 wells, all vertical, 55 of them producing less
  than 150 m³/d of oil. Nothing here speaks for deviated wells, gas wells or high rates.
- **The methods were tested on these wells.** Aziz et al. and Chierici et al. each give
  the errors of their own method in their own wells, and so `aziz_govier_fogarasi` and
  `chierici` are at home in one of the two sets.
- **The fluids are not those of the wells.** rodlift's correlations stand for the fluid
  properties, which Aziz et al. do not give. Against those that Chierici et al. measured,
  rodlift's bubble points are from 38 % below to 116 % above them, and the viscosity of
  the eight oils of 8.3 to 12.5 °API is a fifth to a fourteenth of the measured one
  ([`results/summary.md`](results/summary.md)).
- **The methods are rodlift's.** The study measures rodlift's implementation of each
  method. Where a book has modified a method, rodlift keeps both, as
  `hagedorn_brown` and `hagedorn_brown_modified`.

## Run it

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync                          # Python, rodlift at the commit of pyproject.toml
uv run python -m study run       # every traverse, about 4 minutes; writes results/
uv run python -m study check     # every traverse again, compared with results/
uv run pytest                    # the checks of the transcribed tables
```

The CI runs `check` on every change, so the files of `results/` are those that the
pinned rodlift computes. `check` compares each pressure to 0.05 % of its value: a
traverse is accurate to its steps, whose error rodlift estimates at 0.01 % of the
pressure, and the same traverse agrees to about that on two platforms, not to the last
digit. The tables are written from the files, and do not change with the platform.

## Citing

Cite this repository as [`CITATION.cff`](CITATION.cff) says, and the papers of the wells
that you use, as [`data/README.md`](data/README.md) lists them.

## License

The code and the text are under the [Apache License 2.0](LICENSE). The measured values of
`data/` come from the papers cited there, and are not covered by it.
