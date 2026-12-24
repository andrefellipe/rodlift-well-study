"""The bottom-hole pressure of each well by each method of rodlift."""

from __future__ import annotations

import dataclasses
import math
import warnings
from dataclasses import dataclass

import numpy as np
from rodlift import units
from rodlift.exceptions import RodliftError
from rodlift.pvt import BlackOil
from rodlift.traverse import Pipe, pressure_traverse

from study.wells import AzizWell, ChiericiWell

#: Pa in one kgf/cm², by the definition of the kilogram-force.
KG_CM2 = 98_066.5


@dataclass(frozen=True)
class Outcome:
    """A traverse from the wellhead to the bottom of the tubing."""

    #: "ok", the status of an unsuccessful traverse, or the exception that it raised.
    status: str
    #: Pressure at the bottom, Pa; NaN unless the status is "ok".
    pressure: float
    #: The categories of the warnings that it gave, sorted and joined by ";".
    warnings: str
    #: Whether rodlift warned that the inclination of the pipe is outside the range of
    #: the method: one developed for pipelines, used in a vertical well.
    outside_inclinations: bool
    #: The messages of the warnings, each once, in the order given. They are not written
    #: to the results files, which hold the categories.
    messages: tuple[str, ...] = ()


def _traverse(
    pipe: Pipe,
    fluid: BlackOil,
    *,
    liquid_rate: float,
    top_pressure: float,
    top_temperature: float,
    bottom_temperature: float,
    method: str,
) -> Outcome:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            result = pressure_traverse(
                pipe,
                fluid,
                liquid_rate=liquid_rate,
                pressure=top_pressure,
                start="outlet",
                inlet_temperature=bottom_temperature,
                outlet_temperature=top_temperature,
                method=method,
            )
        except RodliftError as error:
            return Outcome(type(error).__name__, math.nan, *_warned(caught))
    if result.status != "ok":
        return Outcome(result.status, math.nan, *_warned(caught))
    return Outcome("ok", float(result.end_pressure), *_warned(caught))


def _warned(caught: list[warnings.WarningMessage]) -> tuple[str, bool, tuple[str, ...]]:
    names = ";".join(sorted({w.category.__name__ for w in caught}))
    messages = tuple(dict.fromkeys(str(w.message) for w in caught))
    inclination = any("range of pipe inclinations" in message for message in messages)
    return names, inclination, messages


# --------------------------------------------------------------------------- #
# Aziz, Govier & Fogarasi (1972)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class AzizCase:
    """What Table 1 does not give: the gas gravity, the temperatures, the pressure base."""

    name: str
    gas_sg: float = 0.75
    #: The pressures of the table taken as absolute (True) or as gauge pressures.
    absolute: bool = True
    top_f: float = 90.0
    surface_f: float = 70.0
    gradient_f_per_100ft: float = 1.5


AZIZ_CASES = (
    AzizCase("base"),
    AzizCase("gas gravity 0.65", gas_sg=0.65),
    AzizCase("gas gravity 0.90", gas_sg=0.90),
    AzizCase("gauge pressures", absolute=False),
    AzizCase("1.0 °F per 100 ft", gradient_f_per_100ft=1.0),
    AzizCase("2.0 °F per 100 ft", gradient_f_per_100ft=2.0),
    AzizCase("120 °F at the top", top_f=120.0),
)


#: The ends between which a draw takes what Table 1 does not give. The gas gravity and the
#: temperature gradient are drawn between the two variations above; the wellhead
#: temperature, between that of the surface, a fluid that arrives as cold as the ground,
#: and the variation of 120 °F.
AZIZ_LIMITS = {
    "gas_sg": (0.65, 0.90),
    "top_f": (70.0, 120.0),
    "gradient_f_per_100ft": (1.0, 2.0),
}
#: How many sets of assumptions the study draws.
DRAWS = 200
#: The seed of the generator of the draws: the year of the paper whose table they complete.
SEED = 1972


def aziz_draws(count: int = DRAWS) -> tuple[AzizCase, ...]:
    """``count`` sets of what Table 1 does not give, each value uniform between its limits.

    The three values of a draw are independent of each other. The first ``n`` draws of a
    larger count are the draws of a count of ``n``: draw 7 is the same in every count.
    """
    names = ("gas_sg", "top_f", "gradient_f_per_100ft")
    uniform = np.random.Generator(np.random.PCG64(SEED)).random((count, len(names)))
    low = np.array([AZIZ_LIMITS[name][0] for name in names])
    high = np.array([AZIZ_LIMITS[name][1] for name in names])
    values = low + uniform * (high - low)
    return tuple(
        AzizCase(
            f"draw {number}",
            gas_sg=float(gas_sg),
            top_f=float(top_f),
            gradient_f_per_100ft=float(gradient),
        )
        for number, (gas_sg, top_f, gradient) in enumerate(values, start=1)
    )


def aziz_bottom_f(well: AzizWell, case: AzizCase) -> float:
    """The temperature at the bottom of a well, °F: that of the surface plus the gradient."""
    return case.surface_f + case.gradient_f_per_100ft * well.depth_ft / 100.0


def aziz_bottom_pressure(well: AzizWell, method: str, case: AzizCase) -> Outcome:
    """The bottom-hole pressure of a well of Aziz et al.; the pressure is in psi as printed."""
    offset = 0.0 if case.absolute else units.P_STANDARD
    water_cut = well.wor / (1.0 + well.wor)
    fluid = BlackOil(
        api=well.api,
        gas_sg=case.gas_sg,
        gor=float(units.scf_per_stb_to_m3_per_m3(well.gor_scf_bbl)),
        water_cut=water_cut,
    )
    pipe = Pipe.vertical_well(
        depth=float(units.ft_to_m(well.depth_ft)), diameter=float(units.ft_to_m(well.id_ft))
    )
    outcome = _traverse(
        pipe,
        fluid,
        liquid_rate=float(units.bbl_per_day_to_m3_per_s(well.oil_bpd * (1.0 + well.wor))),
        top_pressure=float(units.psi_to_pa(well.p_top_psi)) + offset,
        top_temperature=float(units.degf_to_k(case.top_f)),
        bottom_temperature=float(units.degf_to_k(aziz_bottom_f(well, case))),
        method=method,
    )
    return dataclasses.replace(outcome, pressure=float(units.pa_to_psi(outcome.pressure - offset)))


def aziz_error(well: AzizWell, method: str, case: AzizCase) -> float:
    """The error of the bottom-hole pressure of a well, %; NaN where the method gives none."""
    return (aziz_bottom_pressure(well, method, case).pressure / well.p_bottom_psi - 1.0) * 100.0


# --------------------------------------------------------------------------- #
# Chierici, Ciucci & Sclocchi (1974)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ChiericiCase:
    """The inside diameters taken for the nominal sizes of the tubing, in."""

    name: str
    inside_in: tuple[tuple[str, float], ...]

    def inside(self, nominal: str) -> float:
        return dict(self.inside_in)[nominal]


CHIERICI_CASES = (
    ChiericiCase("smaller inside diameters", (("2.875", 2.441), ("3.5", 2.750), ("5", 4.000))),
    ChiericiCase("larger inside diameters", (("2.875", 2.441), ("3.5", 2.992), ("5", 4.408))),
)


def chierici_fluid(well: ChiericiWell, gor: float | None = None) -> BlackOil:
    """The fluid of a case: rodlift's correlations, not fitted to the measured PVT."""
    water_cut = well.wc_pct / 100.0
    return BlackOil(
        api=well.api, gas_sg=well.gas_sg, gor=well.gor if gor is None else gor, water_cut=water_cut
    )


def chierici_bottom_pressure(well: ChiericiWell, method: str, case: ChiericiCase) -> Outcome:
    """The bottom-hole pressure of a case of Chierici et al., kgf/cm² absolute."""
    water_cut = well.wc_pct / 100.0
    pipe = Pipe.vertical_well(
        depth=well.depth_m, diameter=float(units.in_to_m(case.inside(well.tubing_in)))
    )
    outcome = _traverse(
        pipe,
        chierici_fluid(well),
        liquid_rate=float(units.m3_per_day_to_m3_per_s(well.qo_m3d / (1.0 - water_cut))),
        top_pressure=well.pwh_kgcm2a * KG_CM2,
        top_temperature=float(units.degc_to_k(well.twh_c)),
        bottom_temperature=float(units.degc_to_k(well.tbh_c)),
        method=method,
    )
    return dataclasses.replace(outcome, pressure=outcome.pressure / KG_CM2)


@dataclass(frozen=True)
class FluidCheck:
    """rodlift's correlations against the measured oil of a case, at the bottom temperature."""

    #: Bubble point of an oil with the measured Rs at the bubble point, kgf/cm² absolute.
    bubble_point: float
    #: Solution GOR at the measured bubble point, m³/m³.
    rs: float
    #: Oil formation volume factor at the measured bubble point.
    bo: float
    #: Oil viscosity at the measured bubble point, cP.
    viscosity: float


def chierici_fluid_check(well: ChiericiWell) -> FluidCheck:
    fluid = chierici_fluid(well, gor=well.rs_pb)
    temperature = float(units.degc_to_k(well.tbh_c))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        bubble_point = float(fluid.bubble_point(temperature))
        props = fluid.properties(well.pb_kgcm2a * KG_CM2, temperature)
    return FluidCheck(
        bubble_point=bubble_point / KG_CM2,
        rs=float(props.rs),
        bo=float(props.bo),
        viscosity=float(units.pa_s_to_cp(props.oil_viscosity)),
    )
