# rodlift well study

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25386602.svg)](https://doi.org/10.5281/zenodo.25386602)

How close do the 25 pressure-gradient methods of
[rodlift](https://github.com/andrefellipe/rodlift) come to the measured pressures of
flowing oil wells? This repository answers that for two published sets of wells. It uses
rodlift as any user installs it, and anyone can run it again and get the same numbers.

## The wells

Two tables of measured wells, transcribed in [`data/`](data/README.md), with their
sources and how they were checked. A third table is there for what it says of the first:
Table 2 of Espanol, Holmes & Brown (1969), which has 38 of the wells of Aziz et al. and
the pressure drops behind two of their columns of errors.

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
  rodlift's default gravity (1.07). The gas gravity and the two temperatures are also
  drawn together, 200 times ([How firm the order is](#how-firm-the-order-is)).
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
  `pearson` in three of the six variations, and one of five methods when the assumptions
  are drawn together ([below](#how-firm-the-order-is)).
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

## How firm the order is

The variations change one assumption of the wells of Aziz et al. at a time. Here the
three that are numbers change together, 200 times. Each draw takes a gas gravity of 0.65
to 0.90, a wellhead temperature of 70 to 120 °F and a temperature gradient of 1.0 to
2.0 °F per 100 ft, each as likely anywhere between its two ends, and independent of the
other two. The ends are those of the variations, and 70 °F is the temperature that the
study takes for the surface. In each draw, the methods that give a pressure in every one
of the 44 wells are ranked by their mean absolute error.

The table has the ten closest methods of the base case: the error there, the value that
half of the draws are below and the two that 5 % and 95 % of them are below, the draws
where the method is the closest of all and among the three closest, and its best and
worst place in a draw. Every method is in [`results/summary.md`](results/summary.md),
what each draw takes in [`results/aziz_draws.csv`](results/aziz_draws.csv), and the error
of each well in each draw in
[`results/aziz_draw_errors.csv`](results/aziz_draw_errors.csv).

<!-- draws: start -->
| Method | Base case | Half of the draws below | 90 % of the draws between | The closest, draws of 200 | Among the three closest | Places |
|---|--:|--:|--:|--:|--:|--:|
| `aziz_govier_fogarasi` | 8.4 | 8.5 | 8.2–9.0 | 107 | 193 | 1–4 |
| `pearson` | 8.5 | 8.5 | 8.2–9.0 | 31 | 177 | 1–4 |
| `chierici` | 8.5 | 8.7 | 8.3–9.1 | 1 | 92 | 1–5 |
| `beggs_brill_palmer` | 8.7 | 8.6 | 8.0–9.3 | 56 | 108 | 1–5 |
| `beggs_brill` | 8.9 | 8.8 | 8.4–9.3 | 5 | 30 | 1–8 |
| `hasan_kabir` | 9.1 | 9.2 | 8.7–9.9 | 0 | 0 | 5–9 |
| `dukler_minami` † | 9.1 | 9.2 | 8.9–9.8 | 0 | 0 | 5–8 |
| `eaton` † | 9.3 | 9.4 | 9.0–9.7 | 0 | 0 | 6–12 |
| `dukler_eaton` † | 9.4 | 9.5 | 9.1–9.9 | 0 | 0 | 7–10 |
| `duns_ros` | 10.3 | 10.4 | 9.4–12.0 | 0 | 0 | 10–14 |
<!-- draws: end -->

- **Which method is the closest depends on what the paper does not give.**
  `aziz_govier_fogarasi` is the closest in 107 of the 200 draws, `beggs_brill_palmer` in
  56, `pearson` in 31, `beggs_brill` in 5 and `chierici` in 1. Their errors overlap: 90 %
  of the draws give 8.2 to 9.0 % for the first of them and 8.0 to 9.3 % for the second.
- **`aziz_govier_fogarasi` is among the three closest in 193 of the 200 draws**, and
  `pearson` in 177. No method but those five is among the three closest in any draw, and
  none is above the fifth place.
- **From the 17th place down, the order is that of the base case in every draw**, but for
  `lockhart_martinelli`, `oliemans` and `yocum`, which change places among themselves.
  `hagedorn_brown_modified` is the 18th and `hagedorn_brown` the last of the 24 in every
  draw, at 15.4 to 21.8 % and 36.5 to 45.2 % in 90 % of them.
- **In one well, the method counts for more than the assumptions.** Of the spread of the
  errors of a well, over the methods and the draws, 96.6 % is between the methods and
  2.4 % between the draws; among the five that are ever the closest, 85.0 % and 13.2 %
  ([`results/summary.md`](results/summary.md)). Over the 44 wells those five come within
  0.9 point of each other in every draw, and there the assumptions decide which is first.

## Against the errors that the papers print

Table 1 of Aziz et al. prints, for each well, the error of four methods: their own, that
of Orkiszewski, and those of Hagedorn & Brown and of Duns & Ros, whose results the paper
takes from Espanol, Holmes & Brown (1969, paper SPE 2553). Table 2 of Chierici et al.
prints that of their own method. A method of rodlift that does what the program of the
paper did gives the same error in each well, as far as the assumptions of this study are
those of the paper. Each row sets the two against each other in the base cases, over the
wells where the paper prints an error: the mean error / the mean absolute error of each,
in per cent, and then the absolute difference between the two errors of a well, in
percentage points.

<!-- printed: start -->
| Paper | Errors printed for | rodlift's method | Wells | Printed, % | rodlift, % | Median difference, points | Wells within 2 points | Wells more than 10 points apart |
|---|---|---|--:|--:|--:|--:|--:|--:|
| Aziz et al. | Aziz et al.'s method | `aziz_govier_fogarasi` | 44 | −0.7 / 8.9 | −2.5 / 8.4 | 1.0 | 28 | 3 |
| Aziz et al. | Orkiszewski | `orkiszewski` | 43 | −2.6 / 8.9 | −7.5 / 10.6 | 2.3 | 21 | 7 |
| Aziz et al. | Orkiszewski | `orkiszewski_modified` | 43 | −2.6 / 8.9 | −6.8 / 10.6 | 2.6 | 19 | 7 |
| Aziz et al. | Hagedorn & Brown (Espanol's results) | `hagedorn_brown_modified` | 35 | −18.2 / 20.5 | −19.4 / 19.9 | 4.9 | 12 | 9 |
| Aziz et al. | Hagedorn & Brown (Espanol's results) | `hagedorn_brown` | 35 | −18.2 / 20.5 | −44.6 / 44.6 | 23.2 | 1 | 30 |
| Aziz et al. | Duns & Ros (Espanol's results) | `duns_ros` | 35 | −4.9 / 11.1 | −8.9 / 10.5 | 4.2 | 11 | 5 |
| Chierici et al. | Chierici et al.'s method | `chierici` | 27 | −0.4 / 4.4 | +2.7 / 6.4 | 3.4 | 7 | 5 |
<!-- printed: end -->

- **`aziz_govier_fogarasi` gives the errors of the paper's own method**: 8.4 % against
  8.9 % in absolute value, with a median difference of 1.0 point and 28 of the 44 wells
  within 2. The three wells more than 10 points apart (27, 45 and 47) are three of the
  four where the paper finds the friction significant (p. 42).
- **The errors printed for Hagedorn & Brown are those of a modified form of the
  method.** The two columns that Aziz et al. take from Espanol et al. are the errors of
  the bottom-hole pressure that follow from the pressure drops of Table 2 of that paper
  ([`data/espanol1969_table2.csv`](data/espanol1969_table2.csv)), in all 38 wells: 72
  of the 76 errors are the same to the 0.1 point that the table prints, three are within
  0.12 point, and the Hagedorn & Brown of well 16 is 0.4 point away (+33.0 printed,
  +33.4 from the drop). And Espanol et al. write that their Hagedorn & Brown "was
  modified in two ways": the holdup was corrected to that of no slippage, and the
  correlation of Griffith & Wallis was included "for the slug flow regime" (their third
  page). Aziz et al. print the errors under the name of the method alone.
- **`hagedorn_brown_modified` gives those errors on average, not well by well**:
  −19.4 / 19.9 % against −18.2 / 20.5 %, within 2 points in 12 of the 35 wells and more
  than 10 points apart in 9. It is another program of a modified form: rodlift takes the
  no-slip holdup where the charts give less, and the method of Griffith & Wallis in
  bubble flow, and Espanol et al. describe theirs in one sentence. Four of the 9 are the
  wells that produce the most water (13, 15, 17 and 29), where the printed errors are 21
  to 58 points below rodlift's. Espanol et al. find their Hagedorn & Brown 53.1 % off in
  the pressure drop, on average, in their eight wells with water, these four among them,
  and conclude that only the method of Orkiszewski predicts such wells.
- **`hagedorn_brown`, the method as published in 1965, does not**: 44.6 % in absolute
  value, and within 2 points of the printed error in one well. No variation of the
  assumptions brings it closer: its median difference is 23.2 to 28.0 points in the
  seven cases, where those of the other five methods are 1.0 to 8.8
  ([`results/summary.md`](results/summary.md)). In 43 of the 44 wells rodlift warns that
  the liquid holdup that the method reads from its charts is below the no-slip holdup,
  that of a gas and a liquid that move at one velocity. It is a liquid that rises faster
  than the gas, which upward flow does not allow. Brill & Mukherjee (*Multiphase Flow in
  Wells*, 1999, p. 30) write that the values of the charts "are often less than no-slip
  holdup values", and list the modifications in use, those of `hagedorn_brown_modified`
  among them. Lawson & Brill (1974) ran the method on 726 well tests, the 44 of Espanol
  among them, with its charts extended as their appendix lists, where nothing keeps the
  holdup above the no-slip one. They too find that it "underpredicts pressure loss for
  lighter oils" (p. 910): by about a third, on average, for the oils of 35 °API and more,
  as read from their Fig. 2.
- **Two programs of the time are as far apart as rodlift is from one of them.** Espanol
  et al. also ran the method of Orkiszewski, which Aziz et al. programmed themselves. In
  the 35 wells of Espanol that Aziz et al. do not question, the errors of the two
  programs differ by a median of 2.8 points, and by more than 10 points in 7 wells;
  `orkiszewski` differs from the program of Aziz et al. by a median of 2.6 points, and
  by more than 10 in 7 ([`results/summary.md`](results/summary.md)).
- **`orkiszewski` and `duns_ros` are below the printed errors**, by 4.9 and 4.0 points
  on average, with median differences of 2.3 and 4.2 points. What Table 1 does not give
  moves them: with a gas gravity of 0.90, the medians are 1.5 and 2.9 points.
- **`chierici` is not as close to the errors of Chierici et al.**: 6.4 % against 4.4 %
  in absolute value, with a median difference of 3.4 points. The fluid of the study is
  not fitted to the oils that the paper measured (below).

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
- **The draws are not a measure of chance.** They take every value between two ends that
  this study chose as equally likely, and the three as independent of each other. They
  say how far the errors move between those ends, not how likely a gas gravity or a
  temperature was in these wells. Being independent, the three can also disagree: in 8
  of the 8,800 pairs of a well and a draw, all in the three shallowest wells, the
  wellhead is warmer than the bottom, by up to 5.7 °F.
- **The methods are rodlift's.** The study measures rodlift's implementation of each
  method. Where a book has modified a method, rodlift keeps both, as
  `hagedorn_brown` and `hagedorn_brown_modified`.

## Run it

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync                              # Python, rodlift at the version of pyproject.toml
uv run python -m study run           # every traverse; writes results/ and the tables
uv run python -m study check         # the cases and the first ten draws again, against results/
uv run python -m study check --all   # the same with every draw
uv run pytest                        # checks of the tables, of the comparison and of the draws
```

The traverses are shared among the processors of the machine, or among as many processes
as `--processes` says, and the results do not depend on it. With 12 processes on a
laptop, `run` and `check --all` take about 10 minutes each, and `check` about one. On the
machines of the CI, `check` has taken 5 to 12 minutes, and `check --all` two hours.

The CI runs `check` on every change, and `check --all` after every change of `main`, so
the files of `results/` are those that the pinned rodlift computes. `check` compares each
pressure to 0.05 % of its value, and each error to 0.2 point: a traverse is accurate to
its steps, whose error rodlift estimates at 0.01 % of the pressure, and the same traverse
agrees to about that on two platforms, not to the last digit. The tables are written from
the files, and do not change with the platform.

## References

The papers of the tables are in [`data/README.md`](data/README.md). The two others:

- Brill, J.P. and Mukherjee, H. (1999). *Multiphase Flow in Wells*. SPE Monograph 17.
  Society of Petroleum Engineers, Richardson, TX.
- Lawson, J.D. and Brill, J.P. (1974). "A statistical evaluation of methods used to
  predict pressure losses for multiphase flow in vertical oilwell tubing." *Journal of
  Petroleum Technology*, 26(8), 903–914. <https://doi.org/10.2118/4267-PA>

## Citing

Cite this repository as [`CITATION.cff`](CITATION.cff) says, and the papers of the wells
that you use, as [`data/README.md`](data/README.md) lists them. Its releases are archived
on Zenodo: [10.5281/zenodo.25386602](https://doi.org/10.5281/zenodo.25386602) names every
version and resolves to the latest, and
[10.5281/zenodo.25386603](https://doi.org/10.5281/zenodo.25386603) is the release 0.1.0.

## License

The code and the text are under the [Apache License 2.0](LICENSE). The measured values of
`data/` come from the papers cited there, and are not covered by it.
