# The measured wells

Two tables of flowing oil wells, and the table that the first takes two of its columns
from, transcribed by hand from the papers that published them. Each file opens with its
reference, the pages that it comes from and what its columns hold; a value is written as
the paper prints it, in the paper's units.

- `aziz1972_table1.csv`: Table 1 of Aziz, Govier & Fogarasi (1972), pp. 42–43. 48
  vertical oil wells with their rates, gas-oil and water-oil ratios, API gravity, depth,
  tubing diameter, and the pressures measured at the top and the bottom of the tubing;
  then the bottom-hole pressure that the authors' method calculates and the errors of four
  methods. The code of each well gives its source (p. 42): `E`, Espanol (38 wells); `CB`,
  the Energy Resources Conservation Board (8); `O`, Orkiszewski (1); `P`, Poettmann and
  Carpenter (1). The paper calls the data of wells 1, 11 and 16 "clearly suspect" and
  questions those of well 48 (p. 42).
- `chierici1974_tables.csv`: Tables 1 and 2 of Chierici, Ciucci & Sclocchi (1974),
  p. 932. 31 cases of oil wells with their rates, gas-oil ratio, water cut, wellhead
  pressure, tubing size, temperatures at the wellhead and the bottom, the measured
  bubble point, solution gas-oil ratio, formation volume factor and viscosity of the oil,
  the separator gas gravity and the salinity of the water; then the measured bottom-hole
  pressure and pressure drop, the drop that the authors' method calculates, its error, and
  the depth. Cases 26 to 29 flow up the annulus between the casing and the tubing.
- `espanol1969_table2.csv`: Table 2 of Espanol, Holmes & Brown (1969). 44 wells with the
  pressures at the top and the bottom of the tubing, the measured pressure drop and the
  depth; then the pressure drop that the paper's program calculates by three methods, and
  its error: Hagedorn & Brown as the paper modified it, Orkiszewski, and Duns & Ros. The
  study runs no method on this table. It is here because 38 of its wells are those that
  Aziz et al. code `E`, with the number of this table, and because the errors that Aziz
  et al. print for Hagedorn & Brown and for Duns & Ros are those of its drops.

## How they were checked

The tables were transcribed from page images, and every value was then compared with the
page a second time. Each table also prints some quantities twice, and
`tests/test_data.py` checks that the two agree: Aziz et al.'s measured bottom-hole
pressure against their calculated one and its error, Chierici et al.'s pressure drop
against the bottom-hole and wellhead pressures, and their calculated drop against its
error, Espanol et al.'s pressure drop against their two pressures, and each calculated
drop against its error. A wrong digit in one of those columns would break the agreement;
a wrong digit in another column would not, and was looked for by the second comparison
only.

The table of Espanol et al. does not always agree with itself: in seven places the
printed error is not that of the drop beside it, and the test lists them. Its scan
leaves a few values unclear or cut off, which the file names.

Two of the tables check each other, in `tests/test_printed.py`. The two pressures and
the depth of the 38 wells of Espanol are the same in the table of Aziz et al. and in
that of Espanol et al. The errors that Aziz et al. print for Hagedorn & Brown and for
Duns & Ros are those of the bottom-hole pressure that follow from the drops of Espanol
et al.: 72 of the 76 are the same to the 0.1 point that is printed, three are within
0.12 point and one is 0.4 point away. Their averages of 20.5 and 11.1 % (p. 44) are those
of the same drops.

Table 4 of Espanol et al., which is not transcribed, gives the oil rate and the gas-oil
ratio of 16 of the 38 wells, and the water rate of five of them. They were compared by
hand with the table of Aziz et al., and are the same but for two gas-oil ratios: 1,619
against the 1,617 scf/bbl of Aziz et al. in well 42 (`E17`), and 1,675 against 1,433 in
well 41 (`E43`), where 1,675 is what Aziz et al. give the next well (43, `E44`). The
study keeps the values of Aziz et al.

## Their use

The values are measurements and calculated results that the cited papers report. They
are given here, with their sources, so that the study can be checked and repeated. The
license of this repository (Apache-2.0) covers its code and its text, not these values.
Cite the papers when you use them:

- Aziz, K., Govier, G.W. and Fogarasi, M. (1972). "Pressure drop in wells producing oil
  and gas." *Journal of Canadian Petroleum Technology*, 11(3), 38–48.
  <https://doi.org/10.2118/72-03-04>
- Chierici, G.L., Ciucci, G.M. and Sclocchi, G. (1974). "Two-phase vertical flow in oil
  wells – prediction of pressure drop." *Journal of Petroleum Technology*, 26(8),
  927–938. <https://doi.org/10.2118/4316-PA>
- Espanol, J.H., Holmes, C.S. and Brown, K.E. (1969). "A comparison of existing
  multiphase flow methods for the calculation of pressure drop in vertical wells." Paper
  SPE 2553, 44th Annual Fall Meeting of the Society of Petroleum Engineers of AIME,
  Denver, 28 September – 1 October. <https://doi.org/10.2118/2553-MS>
