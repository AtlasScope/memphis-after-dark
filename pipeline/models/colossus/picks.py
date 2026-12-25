"""What can be pointed at on the Colossus sites: a name and one short dated statement for every building and kind of machine.

The statements repeat those of research/colossus.json (sources there, and in public/data/colossus/facts.json under the id
given as `fact`). They say who said a thing where it is not measured, and take no side in the dispute about the sites.
"""
import numpy as np
import shapely

from . import first_year, plan
from .heights import ground_at

O = plan.objects()

# Buildings and yards: object ids, title, statement, basis, fact, and the days between which this text holds
HALLS_1 = ["c1_north_hall", "c1_middle_strip", "c1_south_hall", "c1_north_hall_west", "c1_se_annex", "c1_sw_annex"]
OFFICE_1 = ["c1_office", "c1_office_entry"]

PLACES = [
    (HALLS_1 + OFFICE_1, "Electrolux factory", "A new factory for kitchen ranges and ovens. Electrolux began production here in November 2013.", "reconstructed", "site_c1_electrolux", None, "2019-01-31"),
    (HALLS_1 + OFFICE_1, "Electrolux factory", "Kitchen ranges were made here from 2013. In January 2019 Electrolux announced that the plant would close in 2020 (Daily Memphian, January 31, 2019).", "reconstructed", "site_c1_electrolux", "2019-01-31", "2024-06-05"),
    (HALLS_1, "Colossus", "On June 5, 2024 the Greater Memphis Chamber announced xAI's \"Gigafactory of Compute\" in this former Electrolux factory, about 1,250 feet long.", "observed", "build_announced", "2024-06-05", "2024-10-28"),
    (HALLS_1, "Colossus", "NVIDIA says it was built in 122 days and is doubling to 200,000 chips (October 2024). The building is a former Electrolux factory about 1,250 feet long.", "observed", "build_122", "2024-10-28", "2025-08-01"),
    (HALLS_1, "Colossus 1", "The computers fill a former Electrolux factory about 1,250 feet long. Epoch AI estimates that they need about 340 megawatts (June 2026).", "observed", "comp_c1_chips", "2025-08-01", None),
    (OFFICE_1, "Offices of Colossus 1", "The office wing of the former Electrolux factory at 3231 Paul R. Lowry Road. Phoenix Investors had bought the property in December 2023.", "observed", None, "2024-06-05", "2026-05-23"),
    (OFFICE_1, "Offices of Colossus 1", "In May 2026 a SpaceX subsidiary bought this property, 217 acres and 785,000 square feet, for $185 million (Phoenix Investors, May 23, 2026).", "observed", "corp_property", "2026-05-23", None),
    (["c1_fire_tank"], "Fire water tank", "Water for fire fighting: 41 feet across, 39 feet tall, with an orange windsock (laser survey and photographs, 2018 to 2026).", "observed", None, None, None),
    (["c1_sub_north"], "New substation, 161,000 volts", "Built for Colossus on the old truck lot and complete in a satellite image of March 2025. It added 142 megawatts to the first 8 (Memphis's utility, May 2025).", "observed", "power_first_grid", "2024-10-01", None),
    (["c1_sub_northeast"], "Older substation, 161,000 volts", "It served the factory and stands in an aerial photograph of 2014.", "observed", None, None, "2024-06-05"),
    (["c1_sub_northeast"], "Older substation, 161,000 volts", "It stands in an aerial photograph of 2014. Colossus first took 8 megawatts from an existing substation beside the plant (Memphis's utility, May 2025).", "observed", "power_first_grid", "2024-06-05", None),
    (["c1_sub_southeast"], "South-east substation", "Built in 2025. Red bus ducts lead from its five transformers into the south hall (satellite images, September 2025).", "observed", "see_red_ducts", "2025-08-10", None),
    (["c1_logo_island"], "Island in the entrance drive", "A black, teardrop-shaped island with the company's white mark on it, seen from above since March 2025. Before that it was grass. The mark is simplified here.", "observed", "see_island", "2025-03-06", None),
    (["c1_gate_canopy"], "Main gate", "The gate house at 3231 Paul R. Lowry Road, drawn after a company photograph of September 2026. Its roof is in aerial photographs since 2014.", "observed", None, None, None),
    (["c1_car_park"], "Staff parking lot", "About 250 cars stand here in midday images, fewer than 50 in a photograph taken near sunset in September 2026.", "observed", "rhythm_cars", "2024-06-05", None),
    (["c1_crates_white", "c1_crates_row", "c1_crates_roadside", "c1_crates_north"], "Stored goods", "Rows of wrapped boxes, laid out as in a company photograph of September 2026. What is inside is not public.", "observed", None, "2026-06-01", None),
    (["c1_white_stack"], "Wrapped units", "A sheet of white boxes set side by side, seen from September to November 2026 (company photograph, satellite images). What is inside is not public.", "observed", None, "2026-09-10", "2026-11-20"),
    (["c1_solar"], "Solar farm", "Built in 2026 and planned at about 30 megawatts, roughly a tenth of what the data center was estimated to use (TechCrunch, November 2025).", "observed", "power_solar", "2026-05-01", None),
    (["gw_tank_1", "gw_tank_2", "gw_basin_1", "gw_basin_2"], "Water recycling plant", "Under construction since October 2025. It is meant to clean treated wastewater from the city's Maxson plant next door, so that Colossus can cool with it.", "observed", "water_plan", "2025-11-01", "2026-04-15"),
    (["gw_tank_1", "gw_tank_2", "gw_basin_1", "gw_basin_2"], "Water recycling plant", "Meant to clean treated wastewater for cooling. Work on it stopped in April 2026.", "observed", "water_status", "2026-04-15", "2026-12-22"),
    (["gw_tank_1", "gw_tank_2", "gw_basin_1", "gw_basin_2"], "Water recycling plant", "Meant to clean treated wastewater for cooling. Work stopped in April 2026 and resumed in December; the utility expects it to run by the end of 2028.", "observed", "water_status", "2026-12-22", None),
    (["c2_macrohard"], "First hall of Colossus 2", "About 1,670 feet long, on Tulane Road in Memphis. Satellite images of February 2025 show land being cleared beside it.", "observed", "site_growth", "2025-03-01", "2025-10-19"),
    (["c2_macrohard"], "Macrohard", "The first hall of Colossus 2, in Memphis, about 1,670 feet long (measured July 2026). The name on its roof is a joking reference to Microsoft.", "observed", "site_macrohard", "2025-10-19", None),
    (["c2_macrohard"], "Warehouse on Tulane Road", "Roofed by June 2023 (satellite images). The company that was then xAI bought it in early 2025.", "observed", None, "2023-01-01", "2025-03-01"),
    (["c2_macroharder", "c2_macroharder_annex"], "Macroharder", "A former GXO Logistics warehouse of 810,000 square feet in Southaven, Mississippi, just south of the state line (reported February 2026).", "observed", "site_macroharder", "2026-02-17", None),
    (["c2_macroharder"], "Second hall of Colossus 2", "A former GXO Logistics warehouse on Stateline Road in Southaven, Mississippi, just south of the state line (reported February 2026).", "observed", "site_macroharder", "2025-03-01", "2026-02-17"),
    (["c2_macroharder"], "Warehouse on Stateline Road", "Built in 2020 and 2021 (satellite images). It was a warehouse of GXO Logistics (reported February 2026).", "observed", None, "2020-11-01", "2025-03-01"),
    (["c2_minihard"], "Minihard", "The third hall on Tulane Road. Elon Musk said in July 2026 that it would hold 220,000 chips, as many as Macroharder, in a much denser layout.", "observed", "site_minihard", "2026-01-01", None),
    (["c2_longbuilding_1", "c2_longbuilding_2", "c2_longbuilding_3"], "Equipment hall", "One of three long halls built between November 2025 and September 2026 (satellite images). What stands inside has not been published.", "observed", None, "2026-01-15", None),
    (["c2_ebuilding_1", "c2_ebuilding_2", "c2_ebuilding_3"], "Electrical building", "Red bus ducts run from here to Macrohard. They appear to carry electricity, not water (satellite images, 2026).", "observed", "see_red_ducts", "2026-01-15", None),
    (["c2_pipe_bridge"], "Pipe bridge", "Appears to carry cooling water over the road from Macrohard to Macroharder. First seen in satellite images of June 2026.", "observed", None, "2026-05-15", None),
    (["c2_basin_1", "c2_basin_2", "c2_basin_3"], "Stormwater basin", "Dry most of the time, lined with gray rock (company photograph, September 2026).", "observed", None, "2025-10-01", None),
    (["c2_substation"], "Substation of Colossus 2", "TVA connected the campus to its grid by a 500,000-volt line at the end of November 2026. Twelve transformers stood here a month earlier.", "observed", "power_500kv", "2026-06-15", None),
    (["spam_main", "spam_highbay", "spam_south"], "Spam", "This hall once stored Hormel products. Musk says its chips will answer questions for users rather than train new models (November 2026).", "observed", "site_spam", "2026-05-01", None),
    (["spam_main", "spam_highbay", "spam_south"], "Refrigerated warehouse", "It stored Hormel products before it became part of Colossus 2 (reported November 2026).", "observed", "site_spam", None, "2026-05-01"),
    (["gr_west", "gr_east", "gr_link"], "Gun Range", "A data center under construction on the former training ground of Southaven's police and fire departments. The city approved it on September 1, 2026.", "observed", "site_gunrange", "2026-09-05", None),
    (["c1_pump_house"], "Pump house", "Pumps for the fire water tank beside it (company photograph, September 2026).", "observed", None, None, None),
    (["c1_tank_1", "c1_tank_2", "c1_tank_3"], "White tank", "What it holds has not been published. It stands in the company photograph of September 2026.", "observed", None, "2025-09-05", None),
    (["c2_tent_1"], "Work tent", "Put up between mid-September and the end of October 2026 (satellite images).", "observed", None, "2026-10-01", None),
    (["c2_tent_2"], "Work tent", "It has served the building work since October 2025 (satellite images).", "observed", None, "2025-10-01", None),
    (["c2_tent_3", "c2_tent_4"], "Work tent", "One of three at the southern end of this yard in January 2026. The last two were gone by December 20 (satellite images).", "observed", None, "2026-01-01", "2026-12-15"),
    (["c2_substation_hall"], "Switchgear hall", "Part of the campus substation, in place in satellite images since June 2026.", "observed", None, "2026-06-01", None),
    (["c2_ponds"], "Stormwater pond", "Collects rain from the building site (satellite image, October 28, 2026).", "observed", None, "2025-09-01", None),
    (["spam_far_hall", "spam_far_switchyard"], "Switchyard by the railroad", "Stands between the two halves of a battery yard that was bare earth in April 2026 and complete in June (satellite images).", "observed", None, "2026-06-01", None),
    (["gr_tank"], "Older tank", "Stood here before the data center: built between 2018 and August 2025 (laser survey and aerial photographs).", "observed", None, "2019-01-01", None),
    (["pp_building_1", "pp_building_3"], "Building of the power plant", "The plant stands on the site of an earlier gas-fired station, bought in July 2025. What this building holds is not published.", "observed", "site_plant", "2026-06-01", None),
    (["pp_building_2"], "Building of the power plant", "The plant stands on the site of an earlier gas-fired station, bought in July 2025. What this building holds is not published.", "observed", "site_plant", "2026-08-15", None),
    (["pp_tank_1", "pp_tank_2"], "Older tank", "It was here before the power plant: aerial photographs of 2016 and 2023 show it on the cleared site of an earlier gas-fired station. What it holds has not been identified.", "observed", "site_plant", None, None),
    (["pp_parking"], "Builders' parking lot", "About 130 vehicles stood here on October 28, 2026, most of them pickup trucks. The company counts about 6,500 construction jobs (December 2026).", "observed", "money_jobs_differ", "2025-09-01", None),
]
# The walls of the plant went up one after the other
for ids, since in ((["pp_wall_east_inner"], "2025-12-01"), (["pp_wall_east_outer", "pp_wall_south_piece", "pp_wall_rail_s", "pp_wall_rail_n"], "2026-04-01"), (["pp_wall_north", "pp_wall_west"], "2026-06-12")):
    PLACES.append((ids, "Noise wall", "A first wall of about $7 million did not satisfy the neighbors, who have sued over what they call near-constant noise. The company is fighting the lawsuits (2026).", "observed", "com_noise", since, "2026-12-01"))
    PLACES.append((ids, "Noise wall", "Neighbors have sued over what they call near-constant noise; the company is fighting the lawsuits. A wall 64 feet tall is planned here (December 2026).", "observed", "com_noise", "2026-12-01", None))

# Machines: unit, title, statement, basis, fact. A phase given first narrows it to one group.
UNITS = {
    "battery_pair": ("Batteries", "SpaceX says 240 large batteries let Colossus 1 leave the grid at peak times. We count the same number of cabinets in satellite images of 2026.", "observed", "power_battery_c1"),
    "battery_dense": ("Batteries", "SpaceX says 240 large batteries let Colossus 1 leave the grid at peak times. We count the same number of cabinets in satellite images of 2026.", "observed", "power_battery_c1"),
    "battery_module_c2": ("Tesla batteries", "Each cabinet is nearly 30 feet long. We count 1,377 at the Colossus 2 sites, the same number as the analysts at SemiAnalysis (December 2026).", "observed", "see_batteries"),
    "chiller_trailer": ("Chiller on a trailer", "Nearly 300 of these stood round the two largest halls on October 28, 2026. They cool the water that runs past the computer chips.", "observed", "see_chillers"),
    "fan_small_dry": ("Dry cooler", "Works like a car radiator: fans draw air past closed pipes, so no steam rises. This bank has 144 fans (counted October 2026).", "observed", "see_fans"),
    "fan_large_dry": ("Dry cooler", "Works like a car radiator: 66 large fans draw air past closed pipes, so no steam rises (counted October 2026).", "observed", "see_fans"),
    "fan_small_evap": ("Evaporative coolers", "Water evaporates in 26 of these cells. Colossus 1 uses about 800,000 gallons a day, mostly for cooling, the utility says (December 2026).", "observed", "water_c1"),
    "tower_cell_large": ("Cooling tower", "One of seven large cells built between March and September 2025. What rises from them on cool days is steam from evaporating water.", "observed", "water_steam"),
    "turbine_smt130_scr": ("Gas turbine on a trailer", "Satellite images of 2026 show 12 here. In its first year up to 35 ran without an air permit; the health department says temporary ones needed none. In July 2025 it permitted 15.", "observed", "turb_c1_now"),
    "turbine_pe6000": ("Permanent gas turbine", "One of 41 that Mississippi approved on March 11, 2026: eight of this kind, about 48 megawatts each, with stacks 70 feet tall.", "observed", "turb_stacks"),
    "turbine_pgm130": ("Permanent gas turbine", "One of 41 that Mississippi approved on March 11, 2026: 17 of this kind, about 16 megawatts each, with stacks 50 feet tall.", "observed", "turb_stacks"),
    "turbine_titan350": ("Permanent gas turbine", "One of 41 that Mississippi approved on March 11, 2026: 16 of this kind, up to 38 megawatts each, with stacks 80 feet tall.", "observed", "turb_stacks"),
    "transformer_large": ("Transformer", "Changes the high voltage of the grid into the lower voltage of the site (satellite images, October 2026).", "observed", None),
    "transformer_padmount": ("Transformer", "Raises the voltage of one turbine to that of the site (satellite images, October 2026).", "observed", None),
    "water_tank": ("Water tanks of TVA Allen", "Four tanks hold 10 million gallons of city water for cooling. Wells drilled for the plant went unused after arsenic and lead were found on the site (Wikipedia, December 2026).", "observed", None),
    "radome": ("White dome", "One of ten seen since June 2026. They look like covers of Starlink ground antennas and fit an application to the FCC, but no official source identifies them.", "observed", "sky_domes"),
}
TRAILERS = ("Temporary gas turbine", "The company agreed in July 2026 to remove all temporary units by mid-July 2027. The NAACP alleges they needed air permits; the company says mobile units do not.", "observed", "turb_order")
RENTED = ("Chiller on a trailer", f"About {round(len(first_year.CHILLERS + first_year.CHILLERS_NORTH), -1)} rented chillers stood west of the hall in June 2025 (aerial photograph). All were gone by February 2026 (satellite images).", "observed", None)
GROUPS = {
    ("pp_trailers", None): TRAILERS,
    ("spam_cooler", None): ("Dry cooler", "Works like a car radiator: fans draw air past closed pipes, so no steam rises. We count 45 here (October 2026).", "observed", None),
    ("c2_crew", None): ("Change of shifts", "About thirty people in high-visibility vests stand round a light tower here in a company photograph taken near sunset in September 2026.", "reconstructed", None),
    ("c1_chillers_2025", None): RENTED,
    ("c1_chillers_north", None): RENTED,
    ("c1_batt_then", None): ("Batteries", "Battery cabinets stood here in 2025 (aerial photograph of June). They were gone or had moved by February 2026 (satellite images).", "observed", "power_battery_c1"),
    ("c1_turbines_small", None): ("Gas turbine on a trailer", "One of up to 35 that ran here in the first year. Places follow a satellite image of March 2025; the makes of these smaller sets are not identified.", "reconstructed", "turb_c1_history"),
    ("c1_sub2", "transformer_large"): ("Transformer", "One of five in the substation of 2025. Red bus ducts lead from here into the south hall (satellite images).", "observed", "see_red_ducts"),
    ("c2_substation", "transformer_large"): ("Transformer", "One of twelve in place on October 28, 2026. TVA connected the campus to its grid at 500,000 volts a month later.", "observed", "power_500kv"),
}


def outlines(o):
    """Rings of an object: its polygons, a circle round its centre, or a strip along its path."""
    if o.get("polygons") or o.get("polygon"):
        return [np.asarray(r, float) for r in (o.get("polygons") or [o["polygon"]])]
    if o.get("centre"):
        d = (o.get("diameter_m") or o.get("length_m") or 10) / 2
        t = np.linspace(0, 2 * np.pi, 13)[:-1]
        return [np.asarray(o["centre"], float) + d * np.stack([np.cos(t), np.sin(t)], 1)]
    if o.get("path"):
        return [np.asarray(shapely.LineString(o["path"]).buffer(1.8, cap_style="flat", join_style="mitre").exterior.coords)[:-1]]
    return []


def places():
    """Upright prisms with their text, in scene heights."""
    out, texts = [], []
    for ids, title, detail, basis, fact, since, until in PLACES:
        texts.append({"title": title, "detail": detail, "basis": basis, "fact": fact, "since": since, "until": until})
        for i in ids:
            for r in outlines(O[i]):
                base = plan.y(float(ground_at(*r.mean(0))))
                flat = 3.0 if O[i].get("polygon") else 1.5
                out.append({"site": O[i]["site"], "text": len(texts) - 1, "ring": np.round(r, 1).tolist(), "base": round(base - 0.5, 1), "top": round(base + float(O[i].get("height_m") or flat), 1)})
    return texts, out


def of_group(phase, unit):
    for key in ((phase, unit), (phase, None)):
        if key in GROUPS:
            return GROUPS[key]
    return UNITS.get(unit)
