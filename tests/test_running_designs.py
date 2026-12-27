"""The running designs of the three courses being written: one network, one drive, one plant, each said once.

Every lesson of Power Systems computes with labs/power-systems/network_design.py, every lesson of Electric Machines
and Drives with labs/machines-and-drives/drive_design.py, every lesson of Renewable Energy with
labs/renewable-energy/plant_design.py. The three stand on the inverter of the power-electronics course and on each
other. These tests hold the designs together and pin the numbers the plans quote, so that a change of a parameter is a
decision somebody sees and not a drift between lessons.
"""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("labs/power-electronics", "labs/power-systems", "labs/machines-and-drives", "labs/renewable-energy"):
    sys.path.insert(0, str(ROOT / folder))

import drive_design as drive  # noqa: E402
import inverter_core  # noqa: E402
import network_design as network  # noqa: E402
import plant_design as plant  # noqa: E402

DESIGNS = {"labs/power-systems/network_design.py": network, "labs/machines-and-drives/drive_design.py": drive,
           "labs/renewable-energy/plant_design.py": plant}


def leaves(value, path=""):
    """Every quantity of a design: (path, value, unit)."""
    if isinstance(value, dict):
        if set(value) == {"value", "unit"}:
            yield path, value["value"], value["unit"]
        else:
            for key, item in value.items():
                yield from leaves(item, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from leaves(item, f"{path}[{index}]")


class TheThreeDesigns(unittest.TestCase):
    def test_each_design_runs_as_a_table_and_as_data(self):
        for script, module in DESIGNS.items():
            table = subprocess.run([sys.executable, str(ROOT / script)], capture_output=True, text=True, check=True).stdout
            self.assertEqual(table.rstrip("\n").split("\n"), module.table(), script)
            data = json.loads(subprocess.run([sys.executable, str(ROOT / script), "--json"], capture_output=True, text=True, check=True).stdout)
            self.assertEqual(data, json.loads(json.dumps(module.design())), script)
            quantities = list(leaves(data))
            self.assertGreaterEqual(len(quantities), 30, script)
            for path, value, unit in quantities:
                self.assertTrue(isinstance(value, (int, float)) and math.isfinite(value), f"{script}{path}")
                self.assertTrue(unit, f"{script}{path}")

    def test_each_design_says_that_it_is_assumed_and_no_measurement(self):
        for script, module in DESIGNS.items():
            self.assertIn("not a measurement", module.design()["validation_status"], script)
            self.assertTrue(any("assumed" in line and "manufacturer" in line for line in module.ASSUMED), script)
            head = module.__doc__
            for phrase in ("assumed", "Nothing here is a measurement"):
                self.assertIn(phrase, head, script)

    def test_all_three_stand_on_the_inverter_of_the_course(self):
        point = inverter_core.OperatingPoint()
        self.assertEqual((point.v_dc, point.v_ll_rms, point.f_out, point.power, point.power_factor), (800.0, 400.0, 50.0, 10_000.0, 0.9))
        for module in (network, drive, plant):
            self.assertEqual(module.INVERTER, point)
        self.assertEqual(network.CONVERTER_POWER, point.power)
        self.assertEqual(network.DC_VOLTAGE, point.v_dc)
        self.assertEqual(plant.DC_BUS, point.v_dc)
        self.assertAlmostEqual(network.converter_rated_current(), drive.inverter_current(), places=12)
        self.assertAlmostEqual(drive.inverter_current(), 16.04, places=2)
        self.assertAlmostEqual(drive.phase_voltage_limit(), 800.0 / math.sqrt(3.0), places=9)
        self.assertEqual(drive.CURRENT_LOOP_CROSSOVER, point.f_sw / 20.0)


class TheCourseNetwork(unittest.TestCase):
    def test_the_base_and_the_elements_in_per_unit(self):
        self.assertAlmostEqual(network.z_base(network.V_BASE_HV), 1210.0)
        self.assertAlmostEqual(network.z_base(network.V_BASE_LV), 1.6)
        self.assertAlmostEqual(network.i_base(network.V_BASE_LV), 144.34, places=2)
        self.assertAlmostEqual(abs(network.transformer_impedance()), network.T1_IMPEDANCE)
        self.assertAlmostEqual(network.transformer_impedance().real, 0.01)
        self.assertAlmostEqual(network.cable_impedance(network.CABLE_A_LENGTH), complex(0.08, 0.02))
        self.assertAlmostEqual(network.cable_impedance(network.CABLE_B_LENGTH), complex(0.04, 0.01))
        self.assertAlmostEqual(network.grid_impedance(), complex(0.0, 0.005))
        self.assertAlmostEqual(network.load(), complex(0.4, 0.4 * math.tan(math.acos(0.9))))
        self.assertAlmostEqual(network.generator_reactance(network.G_XD_TRANSIENT), 0.25 * 100.0 / 60.0)
        self.assertLess(network.cable_charging(network.CABLE_A_LENGTH), 10.0)       # var: the capacitance may be left out

    def test_the_fault_levels_the_plan_quotes(self):
        for bus, kilo_amperes in ((2, 3.22), (3, 1.31), (4, 1.97)):
            self.assertAlmostEqual(network.fault_current(bus) / 1e3, kilo_amperes, places=2)
            self.assertAlmostEqual(network.fault_level(bus), math.sqrt(3.0) * 400.0 * network.fault_current(bus), places=6)
        self.assertAlmostEqual(network.thevenin(3), complex(0.09, 0.005 + network.transformer_impedance().imag + 0.02))
        self.assertAlmostEqual(network.short_circuit_ratio(), 122.6, places=1)
        self.assertAlmostEqual(network.CONVERTER_CURRENT_LIMIT * network.converter_rated_current(), 19.2, places=1)

    def test_the_load_sits_at_the_edge_of_the_band(self):
        # The base case is chosen so: the drop of T1 and cable A together is close to the band, which the lessons then
        # treat with a tap, with reactive power and with the converter. A plain two-branch estimate is enough here; the
        # lab of the power-flow lesson solves the network.
        demand, through = network.load(), network.load() - network.CONVERTER_POWER / network.S_BASE
        drop = (network.cable_impedance(network.CABLE_A_LENGTH).real * demand.real + network.cable_impedance(network.CABLE_A_LENGTH).imag * demand.imag
                + network.transformer_impedance().real * through.real + network.transformer_impedance().imag * through.imag)
        self.assertGreater(drop, 0.8 * network.VOLTAGE_BAND)
        self.assertLess(drop, 1.1 * network.VOLTAGE_BAND)
        self.assertLess(abs(demand) * network.i_base(network.V_BASE_LV), network.CABLE_AMPACITY)

    def test_the_converter_is_small_against_this_network_and_the_weak_connection_is_not(self):
        self.assertAlmostEqual(network.converter_base_impedance(), 14.4)
        for ratio in network.WEAK_GRID_RATIOS:
            self.assertAlmostEqual(network.converter_base_impedance() / network.weak_grid_reactance(ratio), ratio)
        self.assertGreater(network.short_circuit_ratio(), 5.0 * max(network.WEAK_GRID_RATIOS))
        # The reactive current in a dip, assumed: nothing above the threshold, then with the missing voltage, up to the limit.
        self.assertEqual(network.dip_reactive_current(0.95), 0.0)
        self.assertAlmostEqual(network.dip_reactive_current(0.75), 0.5)
        self.assertEqual(network.dip_reactive_current(0.2), network.CONVERTER_CURRENT_LIMIT)

    def test_the_settings_the_protection_and_the_pll_lessons_start_from(self):
        # The relay of cable A is set by its operating time for the fault at the end of its cable; with the law of the
        # design that is one time multiplier, and the incomer's follows from the grading margin at the same current.
        def multiplier(seconds, pickup):
            return seconds * (network.fault_current(3) / pickup - 1.0) / network.RELAY_A
        self.assertEqual(network.RELAY_B, 1.0)
        self.assertAlmostEqual(multiplier(network.FEEDER_OPERATING_TIME, network.FEEDER_PICKUP), 0.363, places=3)
        self.assertAlmostEqual(multiplier(network.FEEDER_OPERATING_TIME + network.GRADING_MARGIN, network.INCOMER_PICKUP), 0.376, places=3)
        self.assertEqual(network.design()["limits"]["feeder_operating_time"], {"value": 0.3, "unit": "s"})
        # Graded at the fault at the far end, the two relays are too close at the largest current both see, the fault at
        # bus 2: two inverse-time relays are graded there, and the plan's worked example says so.
        def seconds(tms, pickup, current):
            return tms * network.RELAY_A / (current / pickup - 1.0)
        near = network.fault_current(2)
        feeder = multiplier(network.FEEDER_OPERATING_TIME, network.FEEDER_PICKUP)
        loose = multiplier(network.FEEDER_OPERATING_TIME + network.GRADING_MARGIN, network.INCOMER_PICKUP)
        self.assertAlmostEqual(seconds(loose, network.INCOMER_PICKUP, near) - seconds(feeder, network.FEEDER_PICKUP, near), 0.107, places=3)
        graded = (seconds(feeder, network.FEEDER_PICKUP, near) + network.GRADING_MARGIN) * (near / network.INCOMER_PICKUP - 1.0) / network.RELAY_A
        self.assertAlmostEqual(graded, 0.703, places=3)
        plan = (ROOT / "docs/course-plans/power-systems.md").read_text(encoding="utf-8")
        for quoted in ("(time setting 0.363)", "(0.376)", "only 0.107 s apart", "graded there (0.703)"):
            self.assertIn(quoted, plan)
        # The PLL is a second-order loop: the design gives its natural frequency and its damping, the lesson its gains.
        self.assertEqual((network.PLL_BANDWIDTH, network.PLL_DAMPING), (20.0, 0.707))
        self.assertAlmostEqual(2.0 * network.PLL_DAMPING * 2.0 * math.pi * network.PLL_BANDWIDTH, 177.7, places=1)
        self.assertEqual(network.design()["converter"]["pll_damping"]["value"], network.PLL_DAMPING)
        self.assertEqual(network.design()["generator"]["voltage"], {"value": network.G_VOLTAGE, "unit": "pu"})
        self.assertEqual(network.G_VOLTAGE, 1.0)

    def test_the_island_the_converter_forms_alone(self):
        # The grid-forming lesson: the inverter of the course alone, a load step within its rating, the frequency a
        # droop of 4 % gives and the first rate of change a virtual inertia of 2 s gives, both on its own rating.
        self.assertEqual((network.CONVERTER_ISLAND_LOAD, network.CONVERTER_ISLAND_STEP), (5e3, 3e3))
        self.assertLessEqual(network.CONVERTER_ISLAND_LOAD + network.CONVERTER_ISLAND_STEP, network.CONVERTER_POWER)
        self.assertAlmostEqual(network.CONVERTER_DROOP * network.FREQUENCY * network.CONVERTER_ISLAND_STEP / network.CONVERTER_POWER, 0.6)
        self.assertAlmostEqual(network.CONVERTER_ISLAND_STEP * network.FREQUENCY / (2.0 * network.VIRTUAL_INERTIA * network.converter_rating()), 3.4, places=1)

    def test_the_two_sources_of_the_dc_variant(self):
        self.assertEqual(network.DC_SOURCE_POWER, network.CONVERTER_POWER)
        self.assertAlmostEqual(network.dc_source_current(), 12.5)
        self.assertEqual(network.DC_SOURCE_LENGTHS, (network.CABLE_B_LENGTH, network.CABLE_A_LENGTH))
        self.assertAlmostEqual(network.dc_cable_resistance(200.0), 0.128)
        self.assertAlmostEqual(network.dc_cable_resistance(400.0), 0.256)
        # What the plan quotes for 10 kW over the 200 m of cable B: three conductors at 400 V against two at 800 V.
        ac_current = network.CONVERTER_POWER / (math.sqrt(3.0) * network.V_BASE_LV)
        self.assertAlmostEqual(3.0 * ac_current ** 2 * network.cable_ohms(network.CABLE_B_LENGTH).real, 40.0, places=6)
        self.assertAlmostEqual(network.dc_source_current() ** 2 * network.dc_cable_resistance(network.CABLE_B_LENGTH), 20.0, places=6)
        sources = network.design()["dc_variant"]["sources"]
        self.assertEqual([s["length"]["value"] for s in sources], [200.0, 400.0])

    def test_the_island_stays_within_the_generator_set(self):
        rated = network.G_RATING * network.G_POWER_FACTOR
        self.assertLess(network.ISLAND_LOAD + network.ISLAND_STEP, rated)
        self.assertLess(network.G_DISPATCH, rated)
        self.assertAlmostEqual(network.ISLAND_STEP * network.FREQUENCY / (2.0 * network.G_INERTIA_CONSTANT * network.G_RATING), 4.17, places=2)
        self.assertAlmostEqual(network.G_DROOP * network.FREQUENCY * network.ISLAND_STEP / rated, 0.417, places=3)
        self.assertLess(network.LOAD_POWER / math.sqrt(3.0) / 400.0 / network.LOAD_POWER_FACTOR, network.FEEDER_PICKUP)   # the relay does not pick up on load
        self.assertLess(network.FEEDER_PICKUP, network.INCOMER_PICKUP)
        self.assertLess(network.INCOMER_PICKUP, network.fault_current(3))

    def test_the_generator_set_and_the_converter_share_by_their_ratings(self):
        rated = network.G_RATING * network.G_POWER_FACTOR
        share = network.LOAD_POWER * rated / (rated + network.CONVERTER_POWER)
        self.assertAlmostEqual(share / 1e3, 33.1, places=1)
        self.assertAlmostEqual(50.0 * (1.0 - network.G_DROOP * network.LOAD_POWER / (rated + network.CONVERTER_POWER)), 48.62, places=2)


class TheCourseDrive(unittest.TestCase):
    def test_every_machine_stays_within_the_inverter(self):
        self.assertLessEqual(drive.DC_CURRENT, drive.inverter_current())
        self.assertLess(drive.DC_VOLTAGE, drive.INVERTER.v_dc)
        induction = drive.im_rated()
        self.assertLess(induction["stator_current"], drive.inverter_current())
        self.assertLess(induction["input_power"], drive.INVERTER.power)
        magnets = drive.pm_rated()
        self.assertLess(magnets["current_rms"], drive.inverter_current())
        self.assertLess(magnets["voltage_rated"], drive.phase_voltage_limit())
        self.assertGreater(magnets["voltage_rated"], 0.85 * drive.phase_voltage_limit())   # sized to use the inverter
        self.assertLess(magnets["shaft_power"] + magnets["copper_loss"], drive.INVERTER.power)
        self.assertGreater(magnets["base_speed"], drive.PM_SPEED)

    def test_every_drive_has_torque_left_to_accelerate_with(self):
        # The fan asks for 80 % of the rated torque at rated speed, and no drive may ask its machine for more current
        # than the limit of the design: without that margin a start never ends and a load step has no answer.
        self.assertEqual(drive.LOAD_SHARE, 0.8)
        dc = drive.dc_rated()
        k = drive.fan_coefficient(dc["torque"], drive.DC_FRICTION, dc["omega"])
        self.assertAlmostEqual(drive.DC_FRICTION + k * dc["omega"] ** 2, 0.8 * dc["torque"])
        magnets = drive.pm_rated()
        self.assertAlmostEqual(magnets["current_limit_peak"], drive.inverter_current() * math.sqrt(2.0))
        self.assertGreater(magnets["torque_mtpa"], 1.15 * drive.PM_TORQUE)

    def test_the_dc_machine_the_plan_quotes(self):
        rated = drive.dc_rated()
        self.assertAlmostEqual(rated["emf"], 376.0)
        self.assertAlmostEqual(rated["torque"], 38.4)
        self.assertAlmostEqual(drive.rpm(rated["omega"]), 1496.0, places=0)
        self.assertAlmostEqual(rated["emf"] * drive.DC_CURRENT, rated["torque"] * rated["omega"])   # electrical power in is mechanical power out
        self.assertAlmostEqual(rated["copper_loss"], 384.0)
        self.assertAlmostEqual(rated["friction_loss"], 157.0, places=0)
        self.assertAlmostEqual(rated["shaft_power"] / 1e3, 5.71, places=2)
        self.assertAlmostEqual(rated["efficiency"], 0.865, places=3)
        # What goes in is what comes out and what is lost.
        self.assertAlmostEqual(drive.DC_VOLTAGE * drive.DC_CURRENT + drive.DC_FIELD_POWER,
                               rated["shaft_power"] + rated["copper_loss"] + rated["friction_loss"] + drive.DC_IRON_LOSS + drive.DC_FIELD_POWER)
        self.assertAlmostEqual(rated["kinetic_energy"], 1227.0, places=0)
        self.assertAlmostEqual(2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER * drive.DC_INDUCTANCE, 63.1, places=1)
        self.assertAlmostEqual(2.0 * math.pi * drive.SPEED_LOOP_CROSSOVER * drive.DC_INERTIA / drive.DC_CONSTANT, 13.2, places=1)

    def test_the_induction_machine_the_plan_quotes(self):
        rated, top, start = drive.im_rated(), drive.im_breakdown(), drive.im_point(1.0)
        self.assertAlmostEqual(rated["shaft_power"], drive.IM_POWER, places=3)
        self.assertAlmostEqual(rated["slip"], 0.0284, places=4)
        self.assertAlmostEqual(rated["stator_current"], 14.29, places=2)
        self.assertAlmostEqual(rated["power_factor"], 0.840, places=3)
        self.assertAlmostEqual(rated["shaft_torque"], 49.1, places=1)
        self.assertAlmostEqual(rated["torque"], 49.6, places=1)
        self.assertAlmostEqual(rated["efficiency"], 0.902, places=3)
        # The rated point agrees with itself: current, voltage and power factor give the input power, and the input
        # power is the shaft power plus every loss.
        self.assertAlmostEqual(math.sqrt(3.0) * drive.IM_VOLTAGE * rated["stator_current"] * rated["power_factor"], rated["input_power"], places=6)
        winding = 3.0 * (drive.IM_VOLTAGE / math.sqrt(3.0)) ** 2 / drive.IM_CORE_RESISTANCE
        self.assertAlmostEqual(rated["core_loss"], winding)
        self.assertAlmostEqual(rated["core_loss"], 160.0)
        copper = rated["input_power"] - rated["core_loss"] - rated["air_gap_power"]            # what the stator winding takes
        self.assertGreater(copper, 0.0)
        self.assertAlmostEqual(rated["input_power"], rated["shaft_power"] + copper + rated["air_gap_power"] * rated["slip"]
                               + rated["core_loss"] + drive.IM_FRICTION_LOSS, places=6)
        self.assertAlmostEqual(top["torque"], 153.0, places=0)
        self.assertAlmostEqual(top["slip"], 0.197, places=3)
        # The breakdown torque of the closed form is the largest torque of the circuit, at the slip it names.
        self.assertAlmostEqual(drive.im_point(top["slip"])["torque"], top["torque"], places=6)
        for slip in (0.5 * top["slip"], 1.5 * top["slip"]):
            self.assertLess(drive.im_point(slip)["torque"], top["torque"])
        self.assertAlmostEqual(start["stator_current"], 85.8, places=1)
        self.assertGreater(start["stator_current"] / rated["stator_current"], 5.0)
        self.assertAlmostEqual((drive.IM_LM + drive.IM_LLR) / drive.IM_RR, 0.224)

    def test_the_permanent_magnet_machine_the_plan_quotes(self):
        magnets = drive.pm_rated()
        self.assertAlmostEqual(1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX, 1.5)
        self.assertAlmostEqual(magnets["current_peak"], 20.0)
        self.assertAlmostEqual(magnets["current_rms"], 14.14, places=2)
        self.assertAlmostEqual(drive.pm_torque(0.0, magnets["current_peak"]), drive.PM_TORQUE)
        self.assertAlmostEqual(magnets["frequency"], 200.0)
        self.assertAlmostEqual(magnets["back_emf_peak"], 314.0, places=0)
        self.assertAlmostEqual(magnets["v_d"], -251.0, places=0)
        self.assertAlmostEqual(magnets["v_q"], 324.0, places=0)
        self.assertAlmostEqual(magnets["voltage_rated"], 410.2, places=1)
        self.assertAlmostEqual(magnets["voltage_rated"], math.hypot(magnets["v_d"], magnets["v_q"]))
        self.assertAlmostEqual(magnets["x_d"], 7.54, places=2)
        self.assertAlmostEqual(magnets["x_q"], 12.57, places=2)
        self.assertAlmostEqual(magnets["torque_at_limit_id_zero"], 34.02, places=2)
        self.assertAlmostEqual(magnets["torque_mtpa"], 35.99, places=2)
        self.assertAlmostEqual(magnets["i_d_mtpa"], -6.77, places=2)
        self.assertAlmostEqual(math.hypot(magnets["i_d_mtpa"], magnets["i_q_mtpa"]), magnets["current_limit_peak"])
        # No other current angle of the same current gives more torque.
        peak = magnets["current_limit_peak"]
        angle = math.atan2(-magnets["i_d_mtpa"], magnets["i_q_mtpa"])
        for other in (angle - 0.05, angle + 0.05):
            self.assertLess(drive.pm_torque(-peak * math.sin(other), peak * math.cos(other)), magnets["torque_mtpa"])
        # The base speed is where the currents named need all the voltage, resistance included.
        self.assertAlmostEqual(magnets["base_speed"], 3386.0, places=0)
        self.assertAlmostEqual(drive.pm_voltage(0.0, magnets["current_peak"], drive.pm_omega(magnets["base_speed"])), drive.phase_voltage_limit(), places=6)
        self.assertAlmostEqual(magnets["base_speed_at_limit"], 3582.0, places=0)
        self.assertAlmostEqual(magnets["no_load_speed_limit"], 9679.0, places=0)
        self.assertLess(magnets["characteristic_current"], 2.0 * magnets["current_limit_peak"])   # so that field weakening has a range
        self.assertAlmostEqual(drive.pm_voltage(0.0, magnets["current_peak"], 0.0), drive.PM_RS * magnets["current_peak"])

    def test_field_weakening_has_a_range_of_nearly_constant_power(self):
        torques = [drive.pm_capability(speed)["torque"] for speed in drive.PM_SPEEDS]
        for value, quoted in zip(torques, (36.0, 34.9, 29.3, 23.4)):
            self.assertAlmostEqual(value, quoted, places=1)
        self.assertEqual(torques, sorted(torques, reverse=True))
        powers = [torque * speed * math.pi / 30.0 for torque, speed in zip(torques, drive.PM_SPEEDS)]
        self.assertLess(max(powers[1:]) / min(powers[1:]), 1.1)       # from 4000 rpm to 6000 rpm the power stays within a tenth
        for speed in drive.PM_SPEEDS:
            point = drive.pm_capability(speed)
            self.assertLessEqual(math.hypot(point["i_d"], point["i_q"]), drive.pm_current_limit() + 1e-9)
            self.assertLessEqual(drive.pm_voltage(point["i_d"], point["i_q"], drive.pm_omega(speed)), drive.phase_voltage_limit() + 1e-6)
        self.assertAlmostEqual(drive.pm_capability(1000.0)["torque"], drive.pm_rated()["torque_mtpa"], places=9)

    def test_the_largest_torque_is_the_exact_meeting_point_of_the_two_limits(self):
        # Above the base speed the point lies on the current circle and on the voltage limit at once. A search over the
        # d-axis current, with the largest q-axis current each value allows, never finds more and finds almost as much.
        limit, ceiling = drive.pm_current_limit(), drive.phase_voltage_limit()

        def searched(speed, points=4001):
            omega, best = drive.pm_omega(speed), 0.0
            for k in range(points):
                i_d = -limit * k / (points - 1)
                low, high = 0.0, math.sqrt(max(limit ** 2 - i_d ** 2, 0.0))
                if drive.pm_voltage(i_d, high, omega) > ceiling:
                    if drive.pm_voltage(i_d, 0.0, omega) > ceiling:
                        continue
                    for _ in range(50):
                        middle = 0.5 * (low + high)
                        low, high = (middle, high) if drive.pm_voltage(i_d, middle, omega) < ceiling else (low, middle)
                    high = low
                best = max(best, drive.pm_torque(i_d, high))
            return best

        for speed, quoted in ((4000.0, 34.9), (6000.0, 23.4), (7500.0, 15.5), (9000.0, 7.4)):
            point = drive.pm_capability(speed)
            self.assertAlmostEqual(math.hypot(point["i_d"], point["i_q"]), limit, places=9)
            self.assertAlmostEqual(drive.pm_voltage(point["i_d"], point["i_q"], drive.pm_omega(speed)), ceiling, places=6)
            self.assertAlmostEqual(point["torque"], quoted, places=1)
            found = searched(speed)
            self.assertLessEqual(found, point["torque"] + 1e-9)
            self.assertLess(point["torque"] - found, 0.01)
        self.assertEqual(drive.pm_capability(12000.0)["torque"], 0.0)      # above the speed at which no current within the limit holds the voltage
        # The plan's worked example of the lesson on field weakening quotes the currents of the largest torque to one decimal.
        i_d, i_q = drive.pm_mtpa(limit)
        self.assertEqual((f"{i_d:.1f}", f"{i_q:.1f}"), ("-6.8", "21.6"))
        self.assertIn("36.0 N m at −6.8 A and 21.6 A", (ROOT / "docs/course-plans/machines-and-drives.md").read_text(encoding="utf-8"))

    def test_the_transformer_is_the_one_of_the_course_network(self):
        design = drive.design()["transformer"]
        self.assertEqual(design["rating"]["value"], network.T1_RATING)
        self.assertEqual(design["impedance"]["value"], network.T1_IMPEDANCE)
        full = 0.9 * network.T1_RATING
        self.assertAlmostEqual(full / (full + network.T1_NO_LOAD_LOSS + network.T1_RESISTANCE * network.T1_RATING), 0.9868, places=4)
        self.assertAlmostEqual(math.sqrt(network.T1_NO_LOAD_LOSS / (network.T1_RESISTANCE * network.T1_RATING)), 0.447, places=3)


class TheCoursePlant(unittest.TestCase):
    def test_the_array_is_built_from_the_module_of_the_existing_lab(self):
        module, array, cold = plant.module_point(), plant.array_point(), plant.array_point(cell_temperature=plant.PV_COLD_CELL)
        self.assertAlmostEqual(module["p_mp"], 245.58, places=2)
        self.assertAlmostEqual(array["p_mp"], module["p_mp"] * 36.0)
        self.assertAlmostEqual(array["v_mp"], 533.4, places=1)
        self.assertAlmostEqual(array["v_oc"], 675.0, places=6)
        self.assertGreater(cold["v_oc"], array["v_oc"])
        self.assertLess(cold["v_oc"], plant.DC_BUS)          # a boost converter needs its input below its output, also on a cold morning
        self.assertAlmostEqual(cold["v_oc"], 749.0, places=0)
        self.assertLess(array["p_mp"], plant.INVERTER.power)

    def test_the_battery(self):
        pack = plant.battery()
        self.assertAlmostEqual(pack["nominal_voltage"], 409.6)
        self.assertAlmostEqual(pack["energy"], 20480.0)
        self.assertAlmostEqual(pack["usable_energy"], 16384.0)
        self.assertLess(pack["max_voltage"], plant.DC_BUS)   # the pack stays below the bus: one half-bridge joins them
        self.assertAlmostEqual(pack["power"], 10240.0)
        self.assertAlmostEqual(pack["r0"] + pack["r1"], 0.64)
        self.assertAlmostEqual(pack["r0"] * 25.0, 9.6)
        voltages = [plant.open_circuit_voltage(k / 100.0) for k in range(101)]
        self.assertEqual(voltages, sorted(voltages))
        # Full is where the cell rests at its end-of-charge voltage: a charge at constant voltage then tapers to nothing.
        self.assertTrue(plant.CELL_MIN < voltages[0] and voltages[-1] == plant.CELL_MAX)
        resistance = plant.CELL_R0 + plant.CELL_R1
        self.assertLess(plant.open_circuit_voltage(0.9) + pack["current"] * resistance, plant.CELL_MAX)    # constant current up to 90 %
        self.assertGreater(plant.open_circuit_voltage(0.98) + pack["current"] * resistance, plant.CELL_MAX)  # and not to the end
        self.assertEqual(plant.CHARGE_CUT_OFF * plant.CELL_CAPACITY, 2.5)
        self.assertAlmostEqual(plant.CELLS * plant.open_circuit_voltage(0.5), 422.4)
        with self.assertRaises(ValueError):
            plant.open_circuit_voltage(1.2)

    def test_what_the_battery_lessons_measure_with(self):
        # Counted charge drifts with the offset of the current sensor; the open-circuit voltage corrects it only as well
        # as the curve is steep: the same error of the voltage is a large error of the state of charge where it is flat.
        self.assertEqual((plant.CURRENT_SENSOR_OFFSET, plant.CELL_VOLTAGE_ERROR), (0.1, 5.0e-3))
        self.assertAlmostEqual(plant.CURRENT_SENSOR_OFFSET * 24.0 / plant.CELL_CAPACITY, 0.048)      # of the capacity, in a day
        slope = {low: (plant.open_circuit_voltage(high) - plant.open_circuit_voltage(low)) / (high - low) for low, high in ((0.0, 0.1), (0.2, 0.5))}
        self.assertAlmostEqual(plant.CELL_VOLTAGE_ERROR / slope[0.0], 0.00125)
        self.assertAlmostEqual(plant.CELL_VOLTAGE_ERROR / slope[0.2], 0.03)

    def test_the_kinds_of_storage_are_orders_of_magnitude(self):
        kinds = [kind for kind, *_ in plant.STORAGE_KINDS]
        self.assertEqual(kinds, ["capacitor", "flywheel", "battery", "pumped hydro", "hydrogen"])
        for kind, shortest, longest, smallest, largest in plant.STORAGE_KINDS:
            for value in (shortest, longest, smallest, largest):
                self.assertAlmostEqual(math.log10(value), round(math.log10(value)), msg=f"{kind}: {value} is no power of ten")
            self.assertLess(shortest, longest, kind)
            self.assertLess(smallest, largest, kind)
        # The kinds are in the order of how long they last, and the battery of the plant lies within its kind.
        self.assertEqual([row[1] for row in plant.STORAGE_KINDS], sorted(row[1] for row in plant.STORAGE_KINDS))
        _, shortest, longest, smallest, largest = plant.STORAGE_KINDS[2]
        pack = plant.battery()
        self.assertTrue(shortest < 3600.0 * pack["usable_energy"] / pack["power"] < longest)
        self.assertTrue(smallest < pack["power"] < largest)
        self.assertEqual((plant.decade(1e3, "W"), plant.decade(1e8, "W"), plant.decade(1e2, "s"), plant.decade(1e5, "s")), ("1 kW", "100 MW", "100 s", "10^5 s"))
        self.assertTrue(any("orders of magnitude" in line for line in plant.ASSUMED))

    def test_the_voltage_loop_of_the_dc_link_is_a_decade_below_the_current_loop(self):
        self.assertAlmostEqual(plant.DC_LINK_LOOP_CROSSOVER, drive.CURRENT_LOOP_CROSSOVER / 10.0)
        self.assertAlmostEqual(plant.DC_LINK_LOOP_CROSSOVER, 50.25)

    def test_the_wind_turbine(self):
        self.assertAlmostEqual(plant.swept_area(), 16.62, places=2)
        self.assertAlmostEqual(plant.rated_wind_speed(), 10.91, places=2)
        self.assertAlmostEqual(plant.wind_power(plant.rated_wind_speed()), plant.WIND_RATED_POWER, places=6)
        self.assertAlmostEqual(plant.wind_power(8.0), 1970.0, places=0)
        self.assertEqual((plant.wind_power(2.9), plant.wind_power(15.0), plant.wind_power(20.1)), (0.0, plant.WIND_RATED_POWER, 0.0))
        self.assertAlmostEqual(plant.power_coefficient(plant.TIP_SPEED_RATIO), plant.CP_MAX)
        for ratio in (0.0, 3.0, 6.0, 8.0, 12.0):
            self.assertLess(plant.power_coefficient(ratio), plant.CP_MAX)
        self.assertLess(plant.CP_MAX, 16.0 / 27.0)           # below the limit of an ideal rotor

    def test_the_doubly_fed_variant_the_turbine_is_compared_with(self):
        # At the top of the speed range the stator gives the rating / 1.3 and the rotor converter three tenths of that.
        self.assertEqual(plant.DFIG_SPEED_RANGE, 0.30)
        stator = plant.WIND_RATED_POWER / (1.0 + plant.DFIG_SPEED_RANGE)
        self.assertAlmostEqual(stator / 1e3, 3.85, places=2)
        self.assertAlmostEqual(plant.dfig_converter_power(), plant.DFIG_SPEED_RANGE * stator)
        self.assertAlmostEqual(plant.dfig_converter_power() / 1e3, 1.15, places=2)
        self.assertAlmostEqual(plant.dfig_converter_power() / plant.WIND_RATED_POWER, 0.23, places=2)
        plan = (ROOT / "docs/course-plans/renewable-energy.md").read_text(encoding="utf-8")
        self.assertIn("passes 1.15 kW through its rotor converter at the top of the range, about a quarter of its rating", plan)
        self.assertNotIn("about a third", plan)

    def test_the_day_is_synthetic_and_says_so(self):
        clear, cloudy = plant.day(), plant.day(cloud=True)
        self.assertEqual(len(clear["hour"]), 96)
        for name in ("irradiance", "ambient", "wind_speed", "pv_power", "wind_power", "load", "tariff"):
            self.assertEqual(len(clear[name]), 96, name)
        self.assertEqual({clear["irradiance"][k] for k in range(96) if not plant.SUNRISE < clear["hour"][k] < plant.SUNSET}, {0.0})
        self.assertAlmostEqual(max(clear["irradiance"]), plant.IRRADIANCE_PEAK)
        self.assertLess(cloudy["energy"]["pv_power"], clear["energy"]["pv_power"])
        for name, kilowatt_hours in (("pv_power", 53.1), ("wind_power", 24.1), ("load", 101.2)):
            self.assertAlmostEqual(clear["energy"][name] / 1e3, kilowatt_hours, places=1)
        self.assertAlmostEqual(clear["energy"]["irradiance"] / 1e3, 6.68, places=2)
        self.assertTrue(all(plant.CUT_IN <= speed < plant.rated_wind_speed() for speed in clear["wind_speed"]))
        self.assertLess(max(p + w for p, w in zip(clear["pv_power"], clear["wind_power"])), plant.INVERTER.power)
        self.assertLess(max(clear["load"]), plant.INVERTER.power)
        # The day has a surplus at noon and a deficit in the evening, each larger than nothing and smaller than everything:
        # a battery has work to do and cannot do all of it.
        net = [p + w - load for p, w, load in zip(clear["pv_power"], clear["wind_power"], clear["load"])]
        surplus = sum(x for x in net if x > 0.0) * plant.DAY_STEP
        deficit = -sum(x for x in net if x < 0.0) * plant.DAY_STEP
        usable = plant.battery()["usable_energy"]
        self.assertGreater(surplus, usable)
        self.assertGreater(deficit, 2.0 * usable)
        self.assertAlmostEqual(plant.wind_speed(0.0), plant.wind_speed(24.0))      # the day closes on itself
        self.assertAlmostEqual(plant.site_load(0.0), plant.site_load(24.0), places=3)
        self.assertEqual(sorted(set(clear["tariff"])), [0.15, 0.30])
        self.assertTrue(any("synthetic" in line and "no measured series" in line for line in plant.ASSUMED))
        self.assertIn("synthetic", plant.design()["validation_status"])

    def test_the_cloud_has_edges_and_the_ramp_exceeds_the_limit(self):
        before, under = plant.CLOUD[0] - 1.0 / 3600.0, plant.CLOUD[0] + (plant.CLOUD_EDGE + 1.0) / 3600.0
        self.assertAlmostEqual(plant.irradiance(under, cloud=True) / plant.irradiance(under), plant.CLOUD[2])
        self.assertEqual(plant.irradiance(before, cloud=True), plant.irradiance(before))
        middle = plant.CLOUD[0] + 0.5 * plant.CLOUD_EDGE / 3600.0
        self.assertAlmostEqual(plant.irradiance(middle, cloud=True) / plant.irradiance(middle), 0.5 * (1.0 + plant.CLOUD[2]))
        fall = plant.pv_power(before, cloud=True) - plant.pv_power(under, cloud=True)
        ramp = fall / plant.INVERTER.power / (plant.CLOUD_EDGE / 60.0)
        self.assertGreater(ramp, 5.0 * plant.RAMP_LIMIT)        # per minute: the battery has something to smooth

    def test_the_plant_stands_at_bus_4_of_the_course_network(self):
        design = plant.design()["inverter"]
        self.assertEqual(design["network_bus"], 4)
        self.assertAlmostEqual(design["cable_r"]["value"], 0.064)
        rise = (network.thevenin(4).real * plant.INVERTER.power / network.S_BASE)
        self.assertAlmostEqual(rise, 0.005)                    # 10 kW raise bus 4 by half a per cent with no load on the feeder


if __name__ == "__main__":
    unittest.main()
