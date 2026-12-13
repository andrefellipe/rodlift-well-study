# The measured wells

Two tables of flowing oil wells, transcribed by hand from the papers that published
them. Each file opens with its reference, the pages that it comes from and what its
columns hold; a value is written as the paper prints it, in the paper's units.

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

## How they were checked

Both tables were transcribed from page images, and every value was then compared with the
page a second time. Each table also prints some quantities twice, and
`tests/test_data.py` checks that the two agree: Aziz et al.'s measured bottom-hole
pressure against their calculated one and its error, Chierici et al.'s pressure drop
against the bottom-hole and wellhead pressures, and their calculated drop against its
error. A wrong digit in one of those columns would break the agreement; a wrong digit in
another column would not, and was looked for by the second comparison only.

## Their use

The values are measurements that the cited papers report. They are given here, with
their sources, so that the study can be checked and repeated. The license of this
repository (Apache-2.0) covers its code and its text, not these values. Cite the papers
when you use them:

- Aziz, K., Govier, G.W. and Fogarasi, M. (1972). "Pressure drop in wells producing oil
  and gas." *Journal of Canadian Petroleum Technology*, 11(3), 38–48.
  <https://doi.org/10.2118/72-03-04>
- Chierici, G.L., Ciucci, G.M. and Sclocchi, G. (1974). "Two-phase vertical flow in oil
  wells – prediction of pressure drop." *Journal of Petroleum Technology*, 26(8),
  927–938. <https://doi.org/10.2118/4316-PA>
