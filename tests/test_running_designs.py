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
        self.assertLess(drive.PM_CURRENT, drive.inverter_current())
        self.assertLess(magnets["voltage_rated"], drive.phase_voltage_limit())
        self.assertGreater(magnets["voltage_rated"], 0.9 * drive.phase_voltage_limit())   # sized to use the inverter fully
        self.assertLess(magnets["shaft_power"] + magnets["copper_loss"], drive.INVERTER.power)
        self.assertGreater(magnets["base_speed"], drive.PM_SPEED)

    def test_the_dc_machine_the_plan_quotes(self):
        rated = drive.dc_rated()
        self.assertAlmostEqual(rated["emf"], 376.0)
        self.assertAlmostEqual(rated["torque"], 38.4)
        self.assertAlmostEqual(drive.rpm(rated["omega"]), 1496.0, places=0)
        self.assertAlmostEqual(rated["emf"] * drive.DC_CURRENT, rated["torque"] * rated["omega"])   # electrical power in is mechanical power out
        self.assertAlmostEqual(rated["shaft_power"] / (drive.DC_VOLTAGE * drive.DC_CURRENT), 0.9155, places=4)
        self.assertAlmostEqual(0.5 * drive.DC_INERTIA * rated["omega"] ** 2, 1227.0, places=0)
        self.assertAlmostEqual(2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER * drive.DC_INDUCTANCE, 63.1, places=1)
        self.assertAlmostEqual(2.0 * math.pi * drive.SPEED_LOOP_CROSSOVER * drive.DC_INERTIA / drive.DC_CONSTANT, 13.2, places=1)

    def test_the_induction_machine_the_plan_quotes(self):
        rated, top, start = drive.im_rated(), drive.im_breakdown(), drive.im_point(1.0)
        self.assertAlmostEqual(rated["shaft_power"], drive.IM_POWER, places=3)
        self.assertAlmostEqual(rated["slip"], 0.0284, places=4)
        self.assertAlmostEqual(rated["stator_current"], 14.09, places=2)
        self.assertAlmostEqual(rated["power_factor"], 0.835, places=3)
        self.assertAlmostEqual(rated["shaft_torque"], 49.1, places=1)
        self.assertAlmostEqual(rated["efficiency"], 0.903, places=3)
        self.assertAlmostEqual(top["torque"], 153.0, places=0)
        self.assertAlmostEqual(top["slip"], 0.197, places=3)
        # The breakdown torque of the closed form is the largest torque of the circuit, at the slip it names.
        self.assertAlmostEqual(drive.im_point(top["slip"])["torque"], top["torque"], places=6)
        for slip in (0.5 * top["slip"], 1.5 * top["slip"]):
            self.assertLess(drive.im_point(slip)["torque"], top["torque"])
        self.assertAlmostEqual(start["stator_current"], 85.7, places=1)
        self.assertGreater(start["stator_current"] / rated["stator_current"], 5.0)
        self.assertAlmostEqual((drive.IM_LM + drive.IM_LLR) / drive.IM_RR, 0.224)
        # The power the circuit takes is the power it gives plus its losses.
        losses = (3.0 * rated["stator_current"] ** 2 * drive.IM_RS + rated["air_gap_power"] * rated["slip"] + drive.IM_CORE_LOSS + drive.IM_FRICTION_LOSS)
        self.assertAlmostEqual(rated["input_power"], rated["shaft_power"] + losses, places=6)

    def test_the_permanent_magnet_machine_the_plan_quotes(self):
        magnets = drive.pm_rated()
        self.assertAlmostEqual(1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX, 1.8)
        self.assertAlmostEqual(magnets["i_q_rated_torque"], 16.667, places=3)
        self.assertAlmostEqual(magnets["frequency"], 200.0)
        self.assertAlmostEqual(magnets["back_emf_peak"], 377.0, places=0)
        self.assertAlmostEqual(magnets["voltage_rated"], 438.6, places=1)
        self.assertAlmostEqual(magnets["torque_at_rated_current_id_zero"], 30.55, places=2)
        self.assertAlmostEqual(magnets["torque_mtpa"], 32.11, places=2)
        self.assertAlmostEqual(magnets["i_d_mtpa"], -4.83, places=2)
        self.assertAlmostEqual(math.hypot(magnets["i_d_mtpa"], magnets["i_q_mtpa"]), drive.PM_CURRENT * math.sqrt(2.0))
        # No other current angle of the same current gives more torque.
        peak = drive.PM_CURRENT * math.sqrt(2.0)
        angle = math.atan2(-magnets["i_d_mtpa"], magnets["i_q_mtpa"])
        for other in (angle - 0.05, angle + 0.05):
            self.assertLess(drive.pm_torque(-peak * math.sin(other), peak * math.cos(other)), magnets["torque_mtpa"])
        self.assertAlmostEqual(magnets["base_speed"], 3213.0, places=0)
        self.assertAlmostEqual(magnets["no_load_speed_limit"], 4750.0, places=0)
        self.assertAlmostEqual(drive.pm_voltage(0.0, magnets["i_q_rated_torque"], 0.0), drive.PM_RS * magnets["i_q_rated_torque"])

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
        self.assertAlmostEqual(pack["r0"] + pack["r1"], 0.384)
        voltages = [plant.open_circuit_voltage(k / 100.0) for k in range(101)]
        self.assertEqual(voltages, sorted(voltages))
        self.assertTrue(plant.CELL_MIN < voltages[0] and voltages[-1] < plant.CELL_MAX)
        self.assertAlmostEqual(plant.CELLS * plant.open_circuit_voltage(0.5), 422.4)
        with self.assertRaises(ValueError):
            plant.open_circuit_voltage(1.2)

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

    def test_the_day_is_synthetic_and_says_so(self):
        clear, cloudy = plant.day(), plant.day(cloud=True)
        self.assertEqual(len(clear["hour"]), 96)
        for name in ("irradiance", "ambient", "wind_speed", "pv_power", "wind_power", "load", "tariff"):
            self.assertEqual(len(clear[name]), 96, name)
        self.assertEqual({clear["irradiance"][k] for k in range(96) if not plant.SUNRISE < clear["hour"][k] < plant.SUNSET}, {0.0})
        self.assertAlmostEqual(max(clear["irradiance"]), plant.IRRADIANCE_PEAK)
        self.assertLess(cloudy["energy"]["pv_power"], clear["energy"]["pv_power"])
        for name, kilowatt_hours in (("pv_power", 53.1), ("wind_power", 24.6), ("load", 50.6)):
            self.assertAlmostEqual(clear["energy"][name] / 1e3, kilowatt_hours, places=1)
        self.assertAlmostEqual(clear["energy"]["irradiance"] / 1e3, 6.68, places=2)
        self.assertTrue(all(plant.CUT_IN <= speed < plant.rated_wind_speed() for speed in clear["wind_speed"]))
        self.assertLess(max(p + w for p, w in zip(clear["pv_power"], clear["wind_power"])), plant.INVERTER.power)
        self.assertEqual(sorted(set(clear["tariff"])), [0.15, 0.30])
        self.assertTrue(any("synthetic" in line and "no measured series" in line for line in plant.ASSUMED))
        self.assertIn("synthetic", plant.design()["validation_status"])

    def test_the_plant_stands_at_bus_4_of_the_course_network(self):
        design = plant.design()["inverter"]
        self.assertEqual(design["network_bus"], 4)
        self.assertAlmostEqual(design["cable_r"]["value"], 0.064)
        rise = (network.thevenin(4).real * plant.INVERTER.power / network.S_BASE)
        self.assertAlmostEqual(rise, 0.005)                    # 10 kW raise bus 4 by half a per cent with no load on the feeder


if __name__ == "__main__":
    unittest.main()
