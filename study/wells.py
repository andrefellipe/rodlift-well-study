"""The measured wells and the printed results, as transcribed in ``data/``."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

#: Wells 1, 11 and 16 are "clearly suspect", and well 48 raises "a question about the
#: validity of the data" (Aziz, Govier & Fogarasi 1972, p. 42).
AZIZ_QUESTIONED = frozenset({1, 11, 16, 48})


def _rows(name: str) -> list[dict[str, str]]:
    text = (DATA / name).read_text(encoding="utf-8")
    return list(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))


def _number(text: str) -> float | None:
    return float(text) if text else None


@dataclass(frozen=True)
class AzizWell:
    """One row of Table 1 of Aziz, Govier & Fogarasi (1972), in its units."""

    no: int
    ident: str
    api: float
    oil_bpd: float
    wor: float
    gor_scf_bbl: float
    depth_ft: float
    id_ft: float
    p_bottom_psi: float
    p_top_psi: float
    calc_bhp_proposed_psi: float
    #: Printed errors of the bottom-hole pressure, %; None where the table gives none.
    printed: dict[str, float | None]

    @property
    def questioned(self) -> bool:
        return self.no in AZIZ_QUESTIONED


@dataclass(frozen=True)
class ChiericiWell:
    """One case of Tables 1 and 2 of Chierici, Ciucci & Sclocchi (1974), in their units."""

    case: int
    api: float
    gor: float
    wc_pct: float
    qo_m3d: float
    pwh_kgcm2a: float
    #: Nominal size, in, or "A" for the annulus of 7 5/8 in casing and 2 7/8 in tubing.
    tubing_in: str
    twh_c: float
    tbh_c: float
    pb_kgcm2a: float
    rs_pb: float
    bo_pb: float
    muo_pb_cp: float
    gas_sg: float
    tds_gpl: float | None
    bhp_kgcm2a: float
    dp_meas: float
    dp_calc: float
    err_dp_pct: float
    depth_m: float

    @property
    def annulus(self) -> bool:
        return self.tubing_in == "A"


@dataclass(frozen=True)
class EspanolWell:
    """One row of Table 2 of Espanol, Holmes & Brown (1969), in its units.

    The wells that Aziz, Govier & Fogarasi (1972) code ``E`` are 38 of these, and the errors
    that they print for Hagedorn & Brown and for Duns & Ros are those of these drops.
    """

    no: int
    p_top_psia: float
    p_bottom_psia: float
    dp_measured_psi: float
    depth_ft: float
    #: Calculated pressure drops, psi. ``hagedorn_brown`` is the method as the paper
    #: modified it: the holdup of no slippage, and the correlation of Griffith & Wallis.
    dp_calc_psi: dict[str, float]
    #: Printed errors of the pressure drop, %: (measured - calculated)/measured; None
    #: where the scan cannot be read.
    printed: dict[str, float | None]

    def bhp_error(self, method: str) -> float:
        """Error of the bottom-hole pressure of ``method``, %, with the sign of Aziz et al."""
        calculated = self.p_top_psia + self.dp_calc_psi[method]
        return (calculated / self.p_bottom_psia - 1.0) * 100.0


def espanol() -> list[EspanolWell]:
    """The 44 wells of Table 2 of Espanol, Holmes & Brown (1969)."""
    columns = {"hagedorn_brown": "hb", "orkiszewski": "ork", "duns_ros": "dr"}
    wells = []
    for row in _rows("espanol1969_table2.csv"):
        wells.append(
            EspanolWell(
                no=int(row["no"]),
                p_top_psia=float(row["p_top_psia"]),
                p_bottom_psia=float(row["p_bottom_psia"]),
                dp_measured_psi=float(row["dp_measured_psi"]),
                depth_ft=float(row["depth_ft"]),
                dp_calc_psi={m: float(row[f"dp_{c}_psi"]) for m, c in columns.items()},
                printed={m: _number(row[f"err_{c}"]) for m, c in columns.items()},
            )
        )
    return wells


def aziz() -> list[AzizWell]:
    """The 48 wells of Table 1 of Aziz, Govier & Fogarasi (1972)."""
    wells = []
    for row in _rows("aziz1972_table1.csv"):
        wells.append(
            AzizWell(
                no=int(row["no"]),
                ident=row["ident"],
                api=float(row["api"]),
                oil_bpd=float(row["oil_bpd"]),
                wor=float(row["wor"]),
                gor_scf_bbl=float(row["gor_scf_bbl"]),
                depth_ft=float(row["depth_ft"]),
                id_ft=float(row["id_ft"]),
                p_bottom_psi=float(row["p_bottom_psi"]),
                p_top_psi=float(row["p_top_psi"]),
                calc_bhp_proposed_psi=float(row["calc_bhp_proposed_psi"]),
                printed={
                    "aziz_govier_fogarasi": _number(row["err_proposed"]),
                    "orkiszewski": _number(row["err_orkiszewski"]),
                    "hagedorn_brown": _number(row["err_hagedorn_brown"]),
                    "duns_ros": _number(row["err_duns_ros"]),
                },
            )
        )
    return wells


def chierici() -> list[ChiericiWell]:
    """The 31 cases of Tables 1 and 2 of Chierici, Ciucci & Sclocchi (1974)."""
    wells = []
    for row in _rows("chierici1974_tables.csv"):
        wells.append(
            ChiericiWell(
                case=int(row["case"]),
                api=float(row["api"]),
                gor=float(row["gor"]),
                wc_pct=float(row["wc_pct"]),
                qo_m3d=float(row["qo_m3d"]),
                pwh_kgcm2a=float(row["pwh_kgcm2a"]),
                tubing_in=row["tubing_in"],
                twh_c=float(row["twh_c"]),
                tbh_c=float(row["tbh_c"]),
                pb_kgcm2a=float(row["pb_kgcm2a"]),
                rs_pb=float(row["rs_pb"]),
                bo_pb=float(row["bo_pb"]),
                muo_pb_cp=float(row["muo_pb_cp"]),
                gas_sg=float(row["gas_sg"]),
                tds_gpl=_number(row["tds_gpl"]),
                bhp_kgcm2a=float(row["bhp_kgcm2a"]),
                dp_meas=float(row["dp_meas"]),
                dp_calc=float(row["dp_calc"]),
                err_dp_pct=float(row["err_dp_pct"]),
                depth_m=float(row["depth_m"]),
            )
        )
    return wells
