""" 
Library of ECM functions 
"""

#Importing the necessary libraries
import sys 
import os
sys.path.append(os.path.relpath("../lib/"))
import common_functions as cf
import constants as cnst
import pandas as pd 
import numpy as np 
import numpy_financial as npf 

pd.set_option('chained_assignment',None)
pd.set_option('display.max_columns', None)
from warnings import simplefilter
simplefilter(action="ignore", category=pd.errors.PerformanceWarning)
from IPython.display import display

base_year=cnst.base_year

def year_label(year):
    # if year not in cnst.years_list: return ""
    return f'_{year}'

def validate_fuel_change_values(original, increase, heating, year):
    """
    Data validation rules for heating and cooling energy change.
    1. Energy use should be increasing in degree days 
    2. Rate of change in energy use should not exceed the proportional change in degree days
    """
    if heating: 
        base_DD = cnst.HDD 
        year_DD = cnst.HDD_lookup[year]
    else:
        base_DD = cnst.CDD 
        year_DD = cnst.CDD_lookup[year]
    if year_DD >= base_DD: 
        # If the degree days increase, the amount should increase. 
        increase = np.maximum(0, increase)
        # Here, increase in energy demand should not exceed proportional increase in DD. 
        increase = np.where(  original + increase >= year_DD / base_DD * original,
                                (year_DD / base_DD - 1) * original, # new value is above proportional increase 
                                increase, ) # new value is between original and proportional increase 
    else: 
        # If degree days decrease, the amount should decrease. 
        increase = np.minimum(0, increase)
        # Here, decrease in energy use should not exceed proportional decrease in DD. 
        increase = np.where(  original + increase >= year_DD / base_DD * original,
                                                            increase, # new value is between original and proportional decrease 
                                                            (year_DD / base_DD - 1) * original) # new value is below proportional decrease
    return increase 

def adjust_emissions_and_fuel_for_climate_change(df):
    """
    Adjusts emissions and fuel use for all years to reflect HDD/CDD projections. 
    Uses HDD/CDD slopes estimated from monthly LL84 data and monthly weather records. 
    HDD/CDD projections from 2023 forecast developed for New York Panel on Climate Change 
    """
    for fuel_type in cnst.fuel_types:
        df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}']  = df[cnst.fuel_type_crosswalk[fuel_type]] 
    for year in cnst.years_list:
        # Reduce energy in each category, according to this baseline energy reduction formula. 
        df[f'Adjusted_Emissions{year_label(year)}'] = 0 
        for fuel_type in cnst.fuel_types:
            df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']  = df[cnst.fuel_type_crosswalk[fuel_type]] 
            fuel_used_for_heating = df[f'share_of_{fuel_type}_used_for_Space Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]] 
            fuel_used_for_cooling = df[f'share_of_{fuel_type}_used_for_Space Cooling'] * df[cnst.fuel_type_crosswalk[fuel_type]] 
            if fuel_type == 'Electricity':
            # Adjust electricity production by the difference in HDD from base_year to target year 
                elec_increase_for_heating = (cnst.HDD_lookup[year] - cnst.HDD) * df['Elc_HDD_slope'] * df.CalculaGFA
                elec_increase_for_cooling = (cnst.CDD_lookup[year] - cnst.CDD) * df['Elc_CDD_slope'] * df.CalculaGFA
                elec_increase_for_heating = validate_fuel_change_values(fuel_used_for_heating, elec_increase_for_heating, heating=True, year=year)
                elec_increase_for_cooling = validate_fuel_change_values(fuel_used_for_cooling, elec_increase_for_cooling, heating=False, year=year)
                df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']  += elec_increase_for_heating + elec_increase_for_cooling
                df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] = \
                    (fuel_used_for_heating+ elec_increase_for_heating) / df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
                df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] = \
                    (fuel_used_for_cooling + elec_increase_for_cooling) / df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
            else:
            # For fossil fuel types, distribute the total increase 
                share_of_FF = df[cnst.fuel_type_crosswalk[fuel_type]] / df[[cnst.fuel_type_crosswalk[_fuel] for _fuel in cnst.fossil_fuel_types]].sum(axis=1)
                share_of_FF = share_of_FF.fillna(0)
                total_FF_increase_per_sqft = (cnst.HDD_lookup[year] - cnst.HDD) * df['NGas_HDD_slope'] + (cnst.CDD_lookup[year] - cnst.CDD) * df['NGas_CDD_slope']
                FF_increase_kbtu = share_of_FF * total_FF_increase_per_sqft * df.CalculaGFA
                FF_increase_kbtu =  validate_fuel_change_values(fuel_used_for_heating, FF_increase_kbtu, heating=True, year=year)         
                df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']  += FF_increase_kbtu
                df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] = \
                    (fuel_used_for_heating+ FF_increase_kbtu) / df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
                df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] = \
                    (fuel_used_for_cooling) / df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
            df[f'Adjusted_Emissions{year_label(year)}'] += df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']  * cnst.emissions_by_fuel_year[year][fuel_type]
        for use_type in ['Space Heating','Space Cooling']:
            df[f'{use_type}_total_use{year_label(year)}'] = 0
            for fuel_type in cnst.fuel_types:
                df[f'share_of_{fuel_type}_used_for_{use_type}{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_{use_type}{year_label(year)}'].fillna(0)
                df[f'{use_type}_total_use{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_{use_type}{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']
            for fuel_type in cnst.fuel_types: # loop again after populating total use 
                df[f'share_of_{use_type}_from_{fuel_type}{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_{use_type}{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] / (df[f'{use_type}_total_use{year_label(year)}'] + 1e-31)
        df[f'Adjusted_Emissions_exceedance{year_label(year)}'] = df[f'Adjusted_Emissions{year_label(year)}'] > df[f'Emissions_limit_{year}']
    return df 


def calculate_emissions_reduction_NPV(df, ecm, year):
    years_for_calculation = cf.get_years_for_NPV_calculation(year)
    
    emissions_reduction_NPV = df.apply(lambda x: npf.npv(cnst.discount_rate, x[[f'{ecm}_{_year}_EmissionsReduction (tCO2e)' for _year in years_for_calculation]]), axis=1)
    return emissions_reduction_NPV

def calculate_cost_shift_savings(df):
    """
    Calculates cost savings from shifting heating costs to tenants.
    Field only used for rental properties. 
    """
    for year in cnst.years_list:
        for fuel_type in cnst.fuel_types: 
             # For service water heating, no change anticipated over time - impact is same in all years 
            use_type = 'Service Water Heating'
            df[f'kbtu_of_{fuel_type}_for_{use_type}_{year}'] = df[f'share_of_{fuel_type}_used_for_{use_type}'] * df[cnst.fuel_type_crosswalk[fuel_type]]
            use_type = 'Space Heating' # For space heating, usage decreases over time as HDD decrease 
            df[f'kbtu_of_{fuel_type}_for_{use_type}_{year}'] = df[f'share_of_{fuel_type}_used_for_{use_type}_{year}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}_{year}']
    for year in cnst.years_list:
        years_for_calculation = cf.get_years_for_NPV_calculation(year )
        for use_type in ['Space Heating','Service Water Heating']:
            for price_factor in cnst.elec_price_scenarios:
                price_factor_suffix = '' if price_factor == 1 else f'_{price_factor}xElec'
                df[f'CostShift_{use_type}_{year}'+ price_factor_suffix] = 0
                df[f'CostShift_{use_type}_{year}NPV'+ price_factor_suffix] = 0
                for fuel_type in cnst.fuel_types: 
                    elec_price_factor = price_factor if fuel_type == 'Electricity' else 1
                    df[f'CostShift_{use_type}_{year}'+ price_factor_suffix] += df[f'kbtu_of_{fuel_type}_for_{use_type}_{year}'] * df[f'{cnst.cost_label_crosswalk[fuel_type]}Rate ($/kBtu)'] * elec_price_factor
                    labels = [f'kbtu_of_{fuel_type}_for_{use_type}_{_year}' for _year in years_for_calculation]
                    energy_NPV = cf.get_NPV_reduction(df, labels)
                    df[f'CostShift_{use_type}_{year}NPV'+ price_factor_suffix] += energy_NPV * df[f'{cnst.cost_label_crosswalk[fuel_type]}Rate ($/kBtu)']* elec_price_factor
    return df 

def calculate_cost_savings_and_suitability(df):
    """
    Calculates cost savings from ECMs, total emissions reductions, NPV of emissions reductions, 
    as well as the savings under different cost factors
    """
    for year in cnst.years_list:
        for ecm in cnst.ecm_list:
            # Need to adjust based on whether measure reduces space heating/cooling demand 
            df[f'{ecm}_{year}_total_Reduction_kBtu'] = \
                                df[[f'{ecm}_{fuel_type}_Reduction_kBtu_{year}' for fuel_type in cnst.fuel_types]].sum(axis=1)
            for price_factor in cnst.elec_price_scenarios:
                price_factor_suffix = '' if price_factor == 1 else f'_{price_factor}xElec'
                df[f'{ecm}_{year}_EnergySavingsNPV' + price_factor_suffix] = \
                                    cf.calculate_cost_savings(df, ecm, year, elec_factor=price_factor)
                df[f'{ecm}_{year}_EnergySavings' + price_factor_suffix] = \
                                    cf.calculate_cost_savings(df, ecm, year, num_years=1, elec_factor=price_factor)
            if ecm == 'PECM': continue 
            df[f'{ecm}_{year}_EmissionsReduction (tCO2e)'] = \
                                cf.calculate_emissions_reductions(df, ecm, year)
    # Need to loop through again after all annual reductions are calculated to calculate NPV 
    for year in cnst.years_list:
        for ecm in cnst.ecm_list:
            if ecm == 'PECM': continue 
            df[f'{ecm}_{year}_EmissionsReductionNPV'] = cf.calculate_emissions_reduction_NPV(df, ecm, year )
    # Loop through ECM list to evaluate suitability
    df['Cadence_led_lamps_in_unit_suitable'] = ~df['has_LEDs'].astype(bool)
    df['Cadence_common_area_lighting_suitable'] = ~df['has_LEDs'].astype(bool)

    suitable_list = cf.get_matching_labels(df,'_suitable')
    suitable_ecm_list = [x.split('_suitable')[0] for x in suitable_list]
    for ecm in suitable_ecm_list:
        # Change 2024 energy savings to np.nan where not suitable (this is used to determine which measures to add)
        df[f'{ecm}_UpFrontCost'] = np.where(df[f'{ecm}_suitable'], df[f'{ecm}_UpFrontCost'], np.nan)
        df[f'{ecm}_2024_EnergySavingsNPV'] = np.where(df[f'{ecm}_suitable'], df[f'{ecm}_2024_EnergySavingsNPV'], np.nan)
        # Check if measure is in electrified ECMs, then proceed
        if f'Electrified_{ecm}_2024_EnergySavingsNPV' in df:
            df[f'Electrified_{ecm}_2024_EnergySavingsNPV'] = np.where(df[f'{ecm}_suitable'],
                                                                                    df[f'Electrified_{ecm}_2024_EnergySavingsNPV'], np.nan)
    return df 



# #### These are all cost coefficients that get multiplied by some building attribute. They correspond to different measures. 
# steam traps 
fraction_traps_with_leaks   = 0.15       # TRM uses 50% of annual operating hours, and 15% of traps.
sf_per_heater               = 300       # square feet per heater, such that in a 900 SF apartment there would be three heaters. From project review where heaters were surveyed. 
# low flow water fixtures
low_flow_fixture_cost_per_du = 250      # estimating $250 per du but this measure is often free install by utilities, this cost is for tamper-proof shower and faucet fixtures to ensure persistent savings
                                        #//FIXME (AR) Source?

# common area and in unit lighting      #//FIXME (AR) ConEd as a source makes sense, but can you provide the data used so that it can be validated?
ca_lighting_cost_psf = 0.22             # median from thousands of lighting projects going through the Con Ed rebate program over the past few years    #//FIXME (AR) Clarify if per gfa or common area sf
in_unit_led_bulbs_per_du  = 0.75        # from Con Ed rebate program - many apartments don't need any, so the average is pretty low per building
in_unit_led_cost_per_bulb = 10          # approximate install cost of basic LED bulb - these are often given away free, especially for affordable

# appliances
refrigerator_cost_per_apartment = 800   #// assumed some middle of the road refrigerator cost

# ============================================
# Values dictated by the TRM that don't change
# ============================================
EFFICIENCY_OF_FUELHEAT = 0.82           # default tuned efficiency of the fuel-fired heating system. #//NOTE (AR) 80-82 are standard re: ASHRAE 90.1.

                              # Seasonal Energy Efficiency Rating - efficiency of the cooling equipment
TYPICAL_SEER = 13     # Typical SEER assumption from TRM, page 89.

# Read Certified Reasonable Cost list; this is used to determine costs of retrofits for residential properties
CRC_costs = pd.read_csv(cnst.Step3_in + 'CRC_Feb25.txt', delimiter="$")
CRC_costs.columns = [x.strip() for x in CRC_costs]
for field in CRC_costs:
    CRC_costs[field] = CRC_costs[field].astype(str).str.strip()
CRC_costs['Cost'] = CRC_costs['Cost'].apply(lambda x: float(str(x).replace(',','')))
CRC_costs = CRC_costs.set_index('Item and Description').to_dict()['Cost']

# All costs from HPD's CRC list 
# Distribution System Upgrades 
CRC_cost_per_TRV_OP = CRC_costs['4130 TRVs w/ orifice plates (2 pipe system) Units']    # from HPD's CRC list ; cost for TRVs with orifice plates for 2-pipe system 
master_vent_top_riser = CRC_costs['4150 Master Vents - top of riser Units']  # from HPD's CRC list 
master_vent_bottom_vent = CRC_costs['4161 Master Vents- bottom of vent Units'] # from HPD's CRC list 
master_vent_horizontal_branches = CRC_costs['4162 Master Vents: horizontal branches Units'] # from HPD's CRC list 
new_EMS_per_unit= CRC_costs['5012 Install new EMS or BMS Units'] # from HPD's CRC list  
boiler_controls_per_building = CRC_costs['5031 Boiler Controls Only Units']
boiler_controls_per_unit = CRC_costs['5032 Indoor Sensors Units'] 

CRC_cost_per_steam_trap = CRC_costs['4172 Steam Traps (in-basement traps only) Units']
steam_control_valve = CRC_costs['4171 Steam control valves only Units']

# Electrical Costs 
panel_upgrade_per_apartment = CRC_costs['7180 Apartment Panel DU'] 
meter_per_apartment = CRC_costs['7160 Electric service equipment: with individual meter(QTY) DU'] 
wiring_per_apartment = CRC_costs['7140 All new apartment wiring DU (QTY ONLY) DU'] 
wiring_per_bldg = CRC_costs['7160 Electric service equipment: with individual meter (Entry) Units'] # entry wiring 
wiring_per_room = CRC_costs['7140 All new apartment wiring Room (QTY ONLY) Rooms']
risers_per_apartment = CRC_costs['7190 Risers with individual meter DU'] 
outlet_per_room = CRC_costs['7210 Outlet on new circuit Units']
#  from https://nyelectrificationfacts.com/wp-content/uploads/2022/12/NY-Building-Electrification-Cost_Full-Report_6.22.2022.pdf 
commercial_rewiring_cost_per_sqft = 0.4 

# ASHP 
ASHP_condensing_unit = CRC_costs['5110 Heat Pump ASHP 5 ton cooling/ 27 MBH heat (condensing unit qty) Systems']
ASHP_indoor_unit = CRC_costs['7030 Indoor Unit: ductless VRF type Units']
ASHP_tubing = CRC_costs['7040 Tubing, pads, accessories Systems']
F_HSPF = 0.78 # Per page 255 of TRM, HSPF Climate Adjustment Factor of 0.78 is used to adjust HSPF 
HSPF_to_COP = F_HSPF / 3.412 # HSPF is in terms of watt-hours per BTU; convert to efficiency by this multiplier 
ducted_HSPF = 9 
ductless_HSPF = 10
ASHP_SEER = 15 # minimum SEER, used for cooling efficiency 
# From https://www.energy.gov/femp/articles/minimum-efficiency-requirements-tables-heating-and-cooling-product-categories

# HPWH costs (heat pump water heater)
HPWH_cost_per_unit = CRC_costs['5150 Air to Water Heat Pumps for Domestic Hot Water (HP/DHW) with Tank (must be Energy Star) - 50 MBH (QTY) Units'] #per MBH
HPWH_efficiency = 3.3 # minimum EnergyStar UEF, from https://www.energystar.gov/sites/default/files/ENERGY%20STAR%20Residential%20Water%20Heaters%20Version%205.0%20Specification%20and%20Partner%20Commitments_0.pdf

# Envelope
low_e_window_per_room = CRC_costs['1460 Window, low-e double glazed w/o screen Units']
low_e_window_U_value = 0.27 
roof_exterior_insulation_per_sqft = CRC_costs['1360 Roof (surface + roof plenum insulation) Sq. Ft.']
roof_exterior_insulation_R_value = 60 
exterior_insulation_per_sqft = CRC_costs['1300 Insulation: Exterior Sq. Ft.']
exterior_insulation_delta_R = 15.2 
air_sealing_repointing = CRC_costs['1320 Air Sealing: Repointing exterior masonry walls Sq. Ft.']
air_sealing_PTAC = CRC_costs['1330 Air Sealing: PTACs or AC units Units']

## Helper functions: Calculating heat load 
def UA_loss_heat_load_calculation(building, year):
    # Calculates heat load based on UA loss; following formula from TRM with typical values. 
    HDhrs = cnst.HDD_lookup[year] * 24  # converts HDD to HDhrs
    # F_framing is a framing factor, from ASHRAE. Typically:
    F_framing_walls = 0.25 # Walls: 0.25
    F_framing_ceiling = 0.07 # Ceilings: 0.07
    roof_UA_loss = (1/(building.Roof_R_Value + 1e-20) * building['roof_area'] * (1 - F_framing_ceiling))  # UA loss through roof
    wall_UA_loss = (1/(building.Wall_R_Value + 1e-20) * building.wall_gross_surface_area) * (1 - building.Window_Wall_Ratio) * (1 - F_framing_walls) # UA loss through walls
    window_UA_loss = (building.Window_U_Value * building.wall_gross_surface_area * building.Window_Wall_Ratio)      # UA loss through windows
    heat_load_btu = HDhrs * (roof_UA_loss + wall_UA_loss + window_UA_loss )
    heat_load_kbtu = heat_load_btu / 1000
    return heat_load_kbtu
def Cadence_heat_load_slope(building):

    #this function returns the anticipated actual heating load of the building
    # in units of BTU per square foot per heating degree day
    #               But this is such a complex calculation, it should have more variables. It's typically calculated based on losses from walls, roof, floors, fenestration, and gains from people, fenestration, lighting, equipment. 
    #               Generally, Q = ∑UA x ΔT. Simplified, Q = ∑UA x HDD x .65
    year_built = building.YearBuilt

    if (year_built < 1980):
        if (year_built < 1946):
            value = 4.006
        else:
            value = 3.819
    else:
        if (year_built < 2005):
            value = 2.272
        else:
            value = 1.937
    return value
    
def cadence_heat_load_calculation(building, year):
    heat_load_slope             = Cadence_heat_load_slope(building)
    heat_load_kbtu             = heat_load_slope * cnst.HDD_lookup[year] * building.CalculaGFA / 1e3 
    return heat_load_kbtu

def monthly_heat_load_calculation(building, year):
    kbtu_per_HDD_per_sqft = building['NGas_HDD_slope'] * EFFICIENCY_OF_FUELHEAT + building['Elc_HDD_slope']
    return kbtu_per_HDD_per_sqft * cnst.HDD_lookup[year] * building.CalculaGFA

def heat_pump_energy_load(building, EFFICIENCY, year):
    ''' Energy Savings Estimate ====================
        Below here is uniform for all space heating electrification measures for energy savings.
        should change this to look up system efficiency in TeamBuilding system for this given technology
        '''
    # Ductless systems are more efficient (per https://neep.org/sites/default/files/media-files/cold_climate_air_source_heat_pump_specification_-_version_4.0_final_1.pdf)
    # If building already has PTACs, assume they will convert to PTHP. 
    # If building already has ducts (but does not have PTAC), assume they will use ducts 

    # calculate energy needed by the new heat pump sytem using estimate heat load
    heat_load_kbtu             = UA_loss_heat_load_calculation(building, year)
    if np.isnan(heat_load_kbtu):
        heat_load_kbtu = monthly_heat_load_calculation(building, year)
    if heat_load_kbtu <= 0:
        heat_load_kbtu = cadence_heat_load_calculation(building, year)
    electricity_increase_kbtu  = heat_load_kbtu / EFFICIENCY  # increase electricity use 
    return electricity_increase_kbtu 
def CRC_heat_pump_COP(building):
    return ducted_HSPF * HSPF_to_COP if (building.has_ducts and not building.has_PTAC) else ductless_HSPF * HSPF_to_COP
def CRC_heat_pump_energy_load(building, year):
    efficiency_heat_pump = CRC_heat_pump_COP(building)
    return heat_pump_energy_load(building, efficiency_heat_pump, year)
def CRC_heat_pump_cost(building):
    base_cost = ASHP_condensing_unit * building.unitsres 
    ductless_extra_cost = (ASHP_indoor_unit + ASHP_tubing)*building.numrooms_estimate if not (building.has_ducts or building.has_PTAC) else 0
    ASHP_air_sealing_cost = air_sealing_PTAC if building.has_PTAC else 0 
    return base_cost + ductless_extra_cost + ASHP_air_sealing_cost

def CRC_HPWH(building):
    # == set the end use of the measure and the corresponding fuel type
    dhw_energy_use_kbtu = building['Service Water Heating_total_use']
    #the assumed efficiency of the existing fuel-fired DHW plant today
    old_efficiency = EFFICIENCY_OF_FUELHEAT
    #the assumed efficiency of the new heat pump DHW plant after the retrofit.
    new_efficiency = HPWH_efficiency
    # convert to kwh for now
    # Electricity "savings" in mmbtu (negative because it's an increase)
    electric_increase_kbtu = dhw_energy_use_kbtu * old_efficiency / new_efficiency
    #=== End of energy savings
    return electric_increase_kbtu

def CRC_insulation_roof(building):


    # Don't let roof insulation be a default measure for buildings built after 1999
    # Calculate heat transfer changes first
    F_framing = 0.07                                                                    # TRM default value for roofs / ceilings
    R_old     = building.Roof_R_Value
    # Energy Code-level insulation per TABLE C402.1.3 is required by MFEEP
    R_new = roof_exterior_insulation_R_value # high-efficiency roof option 

    #change in conductivity*area product because of the change in insulation
    UA_change = (1 / R_old - 1 / R_new) * building.roof_area * (1 - F_framing)
    return UA_change           
def CRC_insulation_walls(building):
    # set the end use of the measure and the corresponding fuel type
    # Think about goal R value rather than just adding insulation 
    R_baseline = building.Wall_R_Value
    R_new = R_baseline + exterior_insulation_delta_R
    F_framing = 0.25  # TRM default value for wall framing factor
    wall_gross_surface_area = building.building_footprint_perimeter * building.height_roof_ft
    UA_change = (1 / R_baseline - 1 / R_new) * wall_gross_surface_area * (1 - building.Window_Wall_Ratio) * (1 - F_framing)  # change in conductivity*area product because of the change in insulation
    return UA_change                                                                    

def CRC_window_replacement(building):
    window_U_baseline = building['Window_U_Value']
    window_U_new = low_e_window_U_value # maximum U-value for NYSERDA MF Low-Carbon Pathways Program 
    # Get the estimated window area and do the conductivity * area (UA) calc
    # Then figure out the energy use change based on heating and cooling
    # degree days. Then assign to the energy types used for heating and cooling.
    UA_change               = (window_U_baseline - window_U_new) * building.wall_gross_surface_area * building.Window_Wall_Ratio  #change in conductivity*area product because of the change in insulation
    return UA_change      

def CRC_low_flow_fixtures(building, water_heating_eff=EFFICIENCY_OF_FUELHEAT): 
    delta_t_shower      = 104 - 60.7  # delivery temperature minus ground water temperature, per TRM defaults for NYC 
    new_shower_flow_gpm = 1.5

    # From TRM page 172 
    days_per_year = 365 
    baseline_GPM_shower = 2.5 
    default_shower_throttle = 0.9 
    default_minutes_per_shower = 8.2 
    default_showers_per_day = 0.75
    default_residents_per_apt = 2.0
    F_shower = 1.4 
    days_per_year * (baseline_GPM_shower - new_shower_flow_gpm) * default_shower_throttle / F_shower * default_minutes_per_shower * default_showers_per_day * default_residents_per_apt
    h2o_savings_gallons =  (days_per_year * (baseline_GPM_shower - new_shower_flow_gpm) *
    default_shower_throttle / F_shower * default_minutes_per_shower * default_showers_per_day * default_residents_per_apt)

    lb_per_gallon = 8.33 # 8.33 pounds of water in a gallon per the TRM.
    # 1 BTU per pound of water per degree of temperature change per the TRM.
    # 1,000 BTUs in an kbtu.
    shower_fuel_savings_kbtu = ( building.unitsres         
        * h2o_savings_gallons
        * delta_t_shower
        * lb_per_gallon / 1000
        / water_heating_eff )
    lavatory_water_savings = 33.58 # lavatory water savings / year / DU, in gallons                    # ((GPM_baseline x Throttle_baseline) - (GPM-new x Throttle_new)) x (1/F) x (minutes/unit) x 365
                                                                                            #                     ((1.2 x 0.83) - (1.0 x 0.95)) x (1/1.6) x 1.6 x 2 x 365 = 33.58 
    temperature_rise_lavatory = 25.3 #temperature rise for lavatory sinks                              # (AR) 86 - 60.7 = 25.3
    kitchen_water_savings = 226.665 # kitchen (non lavatory) water savings / year / DU, in gallons
    # ((GPM_baseline x Throttle_baseline) - (GPM-new x Throttle_new)) x (1/F) x (minutes/unit) x 365
    #((1.8 x 0.83) - (1.5 x 0.95)) x (1/1) x (4.5) x 2 x 365 = 226.665
    temperature_rise_kitchen = 32.3 # temperature rise for kitchen (non-lavatory) sinks                # (AR) 93 - 60.7 = 32.3
    aerator_kbtu_change = (lavatory_water_savings*temperature_rise_lavatory + kitchen_water_savings * temperature_rise_kitchen) * (lb_per_gallon / 1000) # convert gallons to pounds with 8.33 lbs/gal, divide by 1e3 to get to kBTU

    aerator_fuel_savings_kbtu = building.unitsres * aerator_kbtu_change / water_heating_eff 

    fuel_savings_kbtu = shower_fuel_savings_kbtu + aerator_fuel_savings_kbtu

    return fuel_savings_kbtu

def common_area_lighting(building):
    lpd_baseline = 0.66                                                            # W/sqft baseline in corridors, per ASHRAE 90.1-2016 Table 9.6.1
    lpd_ee = 0.41                                                                  # W/sqft recommended in corridors, per IECC 2021
    common_sf_pct = 0.10                                                             # 10% of total sqft is assumed to be common
    # watt_baseline = lpd_corridors * common_sf_% * building.CalculaGFA              # W
    hrs = 8760                                                                     # Default to 8760 based on previous experience.
                                                                                    # Should add a variable for dimmers/motion detection
    electric_savings_kwh = (common_sf_pct * building.CalculaGFA * (lpd_baseline - lpd_ee)) / 1000 * hrs
    return electric_savings_kwh*cnst.kBtu_per_kWh
def refrigerators(building):
    baseline_kwh = 810                                                                  # Median kwh per year from TRM: 810. Assume refrigerator with top mounted freezer. 
    F_occupancy  = 1.1                                                                  # TRM table has adjustment for actual occupants. Assuming 2 per apartment average here
    deltakwh     = baseline_kwh * 0.35 * F_occupancy                                    # ENERGY STAR is a 10% more efficient appliance, by definition. https://www.energystar.gov/products/appliances/refrigerators/key_product_criteria
                                                                                        # but on average they save 35% more energy. https://www.energy.gov/energysaver/purchasing-and-maintaining-refrigerators-and-freezers
    HVAC_c = 0.077                                                                      # The increase in space cooling demand due to waste heat from refrigator. TRM assumption.
    electric_savings_kwh = deltakwh * (1 + HVAC_c) * building.unitsres                    
                                                                                        
    return electric_savings_kwh*cnst.kBtu_per_kWh


def calculate_residential_upfrontcost(df):
    df['Electrification_Readiness_UpFrontCost'] = np.where(df.PropertyClass.str.contains('amily'), np.where(df.YearBuilt <= 1946, 
                                                                    (panel_upgrade_per_apartment + meter_per_apartment + wiring_per_apartment + risers_per_apartment) * df.unitsres + \
                                                                      (wiring_per_room + outlet_per_room) * df.numrooms_estimate + wiring_per_bldg, 
                                                                       panel_upgrade_per_apartment * df.unitsres + outlet_per_room * df.numrooms_estimate ),
                                                                       df.CalculaGFA * commercial_rewiring_cost_per_sqft)
    # TRVs
    num_TRVs_with_leaks =  df.CalculaGFA / sf_per_heater * fraction_traps_with_leaks # assumption on amount of orifice plates required - from Cadence 
    df['CRC_TRVs_UpFrontCost'] =  CRC_cost_per_TRV_OP * num_TRVs_with_leaks
    # Steam Traps 
    common_area_traps_per_sqft_footprint = 0.0024 # from Cadence; origin unknown 
    num_common_area_steam_traps = df.building_footprint * common_area_traps_per_sqft_footprint
    df['CRC_Steam_Traps_UpFrontCost'] = num_common_area_steam_traps*CRC_cost_per_steam_trap*fraction_traps_with_leaks 

    # Boiler Controls
    df['CRC_Boiler_Controls_UpFrontCost'] =  df.NumBuild * boiler_controls_per_building + df.unitsres * boiler_controls_per_unit
    # Air Source Heat Pumps
    df['CRC_Heat_Pump_Space_Heating_UpFrontCost'] = df.apply(CRC_heat_pump_cost, axis=1)

    # Next, insulation measures where energy impact depends on space heating electrification
    # These have the same general use type, so the code is largely reused here 
    # EMS, Efficient_Windows, Roof_Insulation, Wall_Insulation 
    df['CRC_Roof_Insulation_UpFrontCost'] = roof_exterior_insulation_per_sqft  * df.roof_area
    df['CRC_Wall_Insulation_UpFrontCost'] = exterior_insulation_per_sqft  * df.building_footprint_perimeter * df.height_roof_ft  * (1 - df.Window_Wall_Ratio)  
    df['CRC_Efficient_Windows_UpFrontCost'] = low_e_window_per_room * df.numrooms_estimate # Assume minimum number of windows permissable by law; 1 per room 

    # CRC_Heat_Pump_DHW
    df['CRC_Heat_Pump_DHW_UpFrontCost'] = HPWH_cost_per_unit * df.unitsres    
    df['CRC_Low-Flow_Fixtures_UpFrontCost'] = df['unitsres']*low_flow_fixture_cost_per_du

    # Lighting and appliance measures (cost and savings from Cadence; not on CRC list) 
    df['Cadence_common_area_lighting_UpFrontCost'] = df['CalculaGFA'] * (ca_lighting_cost_psf )
    df['Cadence_led_lamps_in_unit_UpFrontCost'] = in_unit_led_bulbs_per_du * in_unit_led_cost_per_bulb *df.unitsres
    df['Cadence_refrigerators_UpFrontCost'] =  refrigerator_cost_per_apartment*df.unitsres
    return df 

def calculate_residential_energy_impact(df, year):
    # TRVs
    num_TRVs_with_leaks =  df.CalculaGFA / sf_per_heater * fraction_traps_with_leaks # assumption on amount of orifice plates required - from Cadence 
    # Energy use calculation: from TRM page 347 
    TRV_kbtu_savings_per_HDD_per_unit = 0.4318 # from TRM; ΔMMBtu/HDD/unit = 0.0004318
    for fuel_type in cnst.fossil_fuel_types:
        df[f'CRC_TRVs_{fuel_type}_Reduction_kBtu{year_label(year)}'] = cnst.HDD_lookup[year] * TRV_kbtu_savings_per_HDD_per_unit * num_TRVs_with_leaks * df[f'share_of_Space Heating_from_{fuel_type}{year_label(year)}']
        df[f'CRC_TRVs_{fuel_type}_Reduction_kBtu{year_label(year)}'] = np.minimum(df[f'CRC_TRVs_{fuel_type}_Reduction_kBtu{year_label(year)}'],
                                                                                df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'])

    # Steam Traps 
    common_area_traps_per_sqft_footprint = 0.0024 # from Cadence OneFive 
    num_common_area_steam_traps = df.building_footprint * common_area_traps_per_sqft_footprint

    # Total energy loss calculation, from TRM (page 326)
    btu_per_kbtu = 1000 
    loss_steam = 9.63 # from TRM for sample unit; ideally we would know this 
    hrs_trap_pressurized = 2500 # from TRM sample 
    latent_heat = 953 # from TRM sample 
    F_hrs = 0.5 # Assumes steam traps are failed open for 50% of annual hours. 
    steam_trap_kbtu = num_common_area_steam_traps * loss_steam * latent_heat / EFFICIENCY_OF_FUELHEAT * hrs_trap_pressurized / btu_per_kbtu * F_hrs
    for fuel_type in cnst.fossil_fuel_types: 
        df[f'CRC_Steam_Traps_{fuel_type}_Reduction_kBtu{year_label(year)}'] = steam_trap_kbtu * df[f'share_of_Space Heating_from_{fuel_type}{year_label(year)}']
        df[f'CRC_Steam_Traps_{fuel_type}_Reduction_kBtu{year_label(year)}'] = np.minimum(df[f'CRC_Steam_Traps_{fuel_type}_Reduction_kBtu{year_label(year)}'],
                                                                               df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'])
    
    # Boiler Controls
    boiler_controls_reduction = 0.1 # From TRMv11 page 321 - Boiler - Advanced Control has the energy savings factor of 10% 
    for fuel_type in cnst.fossil_fuel_types:    
        label = f'CRC_Boiler_Controls_{fuel_type}_Reduction_kBtu{year_label(year)}'
        df[label] = df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] * boiler_controls_reduction
        df[label] = np.minimum(df[label], df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'])

    # Air source heat pumps
    this_CRC_heat_pump_energy_load = lambda x: CRC_heat_pump_energy_load(x, year )
    df[f'CRC_Heat_Pump_Space_Heating_electrified_heating{year_label(year)}'] = df.apply(this_CRC_heat_pump_energy_load, axis=1)
    df[f'CRC_Heat_Pump_Space_Heating_electrified_cooling{year_label(year)}'] = df[f'Space Cooling_total_use{year_label(year)}'] * (TYPICAL_SEER / ASHP_SEER) # replacing existing cooling system 
    df[f'CRC_Heat_Pump_Space_Heating_Electricity_Reduction_kBtu{year_label(year)}'] = -(df[f'CRC_Heat_Pump_Space_Heating_electrified_heating{year_label(year)}'] + df[f'CRC_Heat_Pump_Space_Heating_electrified_cooling{year_label(year)}']) 
    heat_pump_efficiency = df.apply(CRC_heat_pump_COP, axis=1)
    for fuel_type in cnst.fuel_types:
        df[f'CRC_Heat_Pump_Space_Heating_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']
        df[f'CRC_Heat_Pump_Space_Heating_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']

    # Next, insulation measures where energy impact depends on space heating electrification
    # These have the same general use type, so the code is largely reused here 
    # EMS, Efficient_Windows, Roof_Insulation, Wall_Insulation 

    for measure_name, UA_change_function in zip(['CRC_Efficient_Windows', 'CRC_Roof_Insulation', 'CRC_Wall_Insulation'], 
                                                [CRC_window_replacement, CRC_insulation_roof, CRC_insulation_walls] ):
        UA_change = df.apply(UA_change_function, axis=1)
        heat_load_reduction_kbtu = UA_change * cnst.HDD_lookup[year] * 24 / 1e3
        cooling_load_reduction_kbtu = UA_change * cnst.CDD_lookup[year] * 24 / 1e3
        fossil_fuel_heat_use_reduction = np.minimum(heat_load_reduction_kbtu / EFFICIENCY_OF_FUELHEAT, df[f'Space Heating_total_use{year_label(year)}']) 
        electrified_heat_use_reduction = np.minimum(heat_load_reduction_kbtu / heat_pump_efficiency, df[f'CRC_Heat_Pump_Space_Heating_electrified_heating{year_label(year)}']) 
        not_electrified_cooling_load_reduction_kbtu = np.minimum(cooling_load_reduction_kbtu / (TYPICAL_SEER / cnst.kBtu_per_kWh), df[f'Space Cooling_total_use{year_label(year)}'])
        electrified_cooling_load_reduction_kbtu = np.minimum(cooling_load_reduction_kbtu / (ASHP_SEER / cnst.kBtu_per_kWh), df[f'CRC_Heat_Pump_Space_Heating_electrified_cooling{year_label(year)}'])
        for fuel_type in cnst.fuel_types:
            # Adjust so that reduction does not exceed use
            heating_reduction = df[f'share_of_Space Heating_from_{fuel_type}{year_label(year)}'] * fossil_fuel_heat_use_reduction   
            heating_reduction = np.minimum(heating_reduction, df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']) 
            cooling_reduction = df[f'share_of_Space Cooling_from_{fuel_type}{year_label(year)}'] * not_electrified_cooling_load_reduction_kbtu     
            cooling_reduction = np.minimum(cooling_reduction, df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'])
            df[f'{measure_name}_{fuel_type}_Reduction_kBtu{year_label(year)}'] += heating_reduction
            df[f'{measure_name}_{fuel_type}_Reduction_kBtu{year_label(year)}'] += cooling_reduction
        df[f'Electrified_{measure_name}_Electricity_Reduction_kBtu{year_label(year)}'] += electrified_cooling_load_reduction_kbtu  + electrified_heat_use_reduction  

    space_heat_reduction_measures = ['CRC_Efficient_Windows', 'CRC_Roof_Insulation', 'CRC_Wall_Insulation','CRC_Boiler_Controls','CRC_TRVs','CRC_Steam_Traps']
    # Need to ensure that collectively, measures that reduce space heating do not result in negative energy use 
    for fuel_type in cnst.fuel_types:
        overall_sum = np.zeros(len(df))
        for ecm in space_heat_reduction_measures:
            label = f'{ecm}_{fuel_type}_Reduction_kBtu{year_label(year)}'
            overall_sum += np.array(df[label].fillna(0))

        for ecm in space_heat_reduction_measures:
            label = f'{ecm}_{fuel_type}_Reduction_kBtu{year_label(year)}'
            df[label] = np.where(overall_sum > df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'],
                                 np.where(overall_sum > 0, 
                                          df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] / overall_sum, 0) * df[label]  ,
                                 df[label])

    # CRC_Heat_Pump_DHW
    for fuel_type in cnst.fuel_types:
        df[f'CRC_Heat_Pump_DHW_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]]
    df[f'CRC_Heat_Pump_DHW_electrified_heating'] = df.apply(CRC_HPWH, axis=1)
    df[f'CRC_Heat_Pump_DHW_Electricity_Reduction_kBtu{year_label(year)}'] += -df[f'CRC_Heat_Pump_DHW_electrified_heating']

    # CRC low flow fixtures - depends on Cadence measure 
    total_water_heating_reduction = df.apply(CRC_low_flow_fixtures, axis=1)
    total_water_heating_reduction = np.minimum(total_water_heating_reduction , df[f'Service Water Heating_total_use'])
    for fuel_type in cnst.fuel_types:
        df[f'CRC_Low-Flow_Fixtures_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_Service Water Heating_from_{fuel_type}'] * total_water_heating_reduction
        df[f'CRC_Low-Flow_Fixtures_{fuel_type}_Reduction_kBtu{year_label(year)}'] = np.minimum(df[f'CRC_Low-Flow_Fixtures_{fuel_type}_Reduction_kBtu{year_label(year)}'], df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]])
    electrified_low_flow_fixtures = lambda x: CRC_low_flow_fixtures(x, HPWH_efficiency)
    df[f'Electrified_CRC_Low-Flow_Fixtures_Electricity_Reduction_kBtu{year_label(year)}'] = df.apply(electrified_low_flow_fixtures, axis=1)

    # Lighting and appliance measures (cost and savings from Cadence; not on CRC list) 

    df[f'Cadence_common_area_lighting_Electricity_Reduction_kBtu{year_label(year)}'] = np.minimum(df.apply(common_area_lighting, axis=1),
                                                                               df[f'share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'])    
    # LED Lamps: Cadence looked through hundreds of completed in-unit lighting projects 
    # and this was the median savings per apartment. 
    # The projects are from the Con Ed / Willdan Multifamily Energy Efficiency Program 
    #  (one of our customers that shared energy project data with us). 
    electric_savings_kwh_per_unit = 38.25
    df[f'Cadence_led_lamps_in_unit_Electricity_Reduction_kBtu{year_label(year)}'] = df.unitsres * electric_savings_kwh_per_unit * cnst.kBtu_per_kWh
    df[f'Cadence_led_lamps_in_unit_Electricity_Reduction_kBtu{year_label(year)}'] = np.minimum(df[f'Cadence_led_lamps_in_unit_Electricity_Reduction_kBtu{year_label(year)}'],
                                                                               df[f'share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'])

    df[f'Cadence_refrigerators_Electricity_Reduction_kBtu{year_label(year)}'] = df.apply(refrigerators, axis=1)
    df[f'Cadence_refrigerators_Electricity_Reduction_kBtu{year_label(year)}'] = np.minimum(df[f'Cadence_refrigerators_Electricity_Reduction_kBtu{year_label(year)}'],
                                                                               df[f'share_of_Electricity_used_for_Other'] * df['Elec_kBtu'])   

    return df 

def calculate_PECM_energy_impact(df, year):
    """
    To measure impact of Article 321 (one-time compliance) measures: 
    """
    # PECM reduction: from TWG report, and suitability analysis on HPD building stock.
    # For these measures, we apply the average across the whole portfolio. Here are suitability rates:
    # ECM_1_suitable      0.334416
    # ECM_5_suitable      0.679654
    # ECM_31_suitable     0.834416
    # ECM_38_suitable     0.546537
    # ECM_50_suitable     1.000000
    # ECM_139_suitable    0.476190
    # ECM_142_suitable    0.108225
    PECM_SH_reduction = 0.334416 * 0.04 + 0.679654 * 0.05 + 0.834416 * 0.1 + 0.476190 * 0.15 + 0.108225 * 0.20 
    PECM_DHW_reduction = 0.06 * 0.546537
    PECM_SC_reduction = 0.10 * 0.834416
    PECM_L_reduction = 0.20 * 1.000000
    for fuel_type in cnst.fuel_types:
        # For non-electrified units, reduce fuel consumption by prescribed rates 
        df[f'PECM_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] * PECM_SH_reduction
        df[f'PECM_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]] * PECM_DHW_reduction
        df[f'PECM_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] * PECM_SC_reduction
        # For electrified units, reduce fuel consumption to 0 for each existing fuel use 
        df[f'Electrified_PECM_SH_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
        df[f'Electrified_PECM_SH_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
        df[f'Electrified_PECM_DHW_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]] 
        df[f'Electrified_PECM_DHW_SH_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]] 
        df[f'Electrified_PECM_DHW_SH_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] 
        df[f'Electrified_PECM_DHW_SH_{fuel_type}_Reduction_kBtu{year_label(year)}'] += df[f'share_of_{fuel_type}_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']

    # Add lighting energy reduction
    df[f'PECM_Electricity_Reduction_kBtu{year_label(year)}'] += df['share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'] * PECM_L_reduction
    df[f'Electrified_PECM_SH_Electricity_Reduction_kBtu{year_label(year)}'] += df['share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'] * PECM_L_reduction
    df[f'Electrified_PECM_DHW_Electricity_Reduction_kBtu{year_label(year)}'] += df['share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'] * PECM_L_reduction
    df[f'Electrified_PECM_DHW_SH_Electricity_Reduction_kBtu{year_label(year)}'] += df['share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'] * PECM_L_reduction
    
    # Add electricity consumption from electrified end uses 
    df[f'Electrified_PECM_DHW_Electricity_Reduction_kBtu{year_label(year)}'] += -df[f'CRC_Heat_Pump_DHW_electrified_heating'] * (1 - PECM_DHW_reduction) 
    df[f'Electrified_PECM_SH_Electricity_Reduction_kBtu{year_label(year)}'] += -df[f'CRC_Heat_Pump_Space_Heating_electrified_heating{year_label(year)}'] * (1 - PECM_SH_reduction) \
        - df[f'CRC_Heat_Pump_Space_Heating_electrified_cooling{year_label(year)}'] * (1 - PECM_SC_reduction)
    df[f'Electrified_PECM_DHW_SH_Electricity_Reduction_kBtu{year_label(year)}'] += -df[f'CRC_Heat_Pump_Space_Heating_electrified_heating{year_label(year)}'] * (1 - PECM_SH_reduction) \
        - df[f'CRC_Heat_Pump_Space_Heating_electrified_cooling{year_label(year)}'] * (1 - PECM_SC_reduction)\
            -df['CRC_Heat_Pump_DHW_electrified_heating'] * (1 - PECM_DHW_reduction) 
    return df 

def calculate_commercial_upfrontcost(df):
    # Clarification: values are from published PDF online version of Carbon Trading Study by Brattle Group
    # https://www.brattle.com/insights-events/publications/carbon-trading-for-new-york-citys-building-sector-report-of-the-local-law-97-carbon-trading-study-group-to-the-new-york-city-mayors-office-of-climate-and-sustainability/
    # ECM No. 1: Boiler Improvements   
    # NA after electrification. 
    df['Brattle_1_UpFrontCost'] = cnst.deflate_2014_2024 * 1.7 * df['CalculaGFA']   
    # ECM No. 3: Commercial Electrical Appliance Efficiency 
    df['Brattle_3_UpFrontCost'] = cnst.deflate_2014_2024 * 0.2 * df['CalculaGFA']
    # ECM No. 4: Commercial Lighting Efficiency 
    df['Brattle_4_UpFrontCost'] = cnst.deflate_2014_2024 * 0.4 * df['CalculaGFA']
    # ECM No. 5: Electrify Cooking
    df['Brattle_5_UpFrontCost'] = cnst.deflate_2020_2024 * 0.72 * df['CalculaGFA']   
    # ECM No. 6: Electrify Space Heating
    total_reduction = np.sum([df[f'Brattle_6_{fuel_type}_Reduction_kBtu'] for fuel_type in cnst.fuel_types], axis=0)
    # Note: source is unclear if cost is proportional to original heating demand or end-state heating demand. We are using original 
    df['Brattle_6_UpFrontCost'] = cnst.deflate_2020_2024 * 0.4 * total_reduction 
    # ECM No. 7: DHW electrification
    total_reduction = np.sum([df[f'Brattle_7_{fuel_type}_Reduction_kBtu'] for fuel_type in cnst.fossil_fuel_types], axis=0)
    df['Brattle_7_UpFrontCost'] = cnst.deflate_2020_2024 * 0.33 * total_reduction    
    # ECM No. 9: Water Submetering 
    df['Brattle_9_UpFrontCost'] = cnst.deflate_2020_2024 * 0.5 * df['CalculaGFA']   
    # ECM No. 10: Partially Electrify Steam Cooling
    df['Brattle_10_UpFrontCost'] = cnst.deflate_2020_2024 * 0.24 * df['CalculaGFA']
    # ECM No. 11: Fully Electrify Steam Cooling 
#     Note: this should only be applied after ECM 10. Therefore, this is the difference between the original values
    df['Brattle_11_UpFrontCost'] = cnst.deflate_2020_2024 * (22 - 0.24) * df['CalculaGFA'] 
    # ECM No. 12: Roof Insulation and Air Sealing
    df['Brattle_12_UpFrontCost'] = 13 * np.where(np.isnan(df['building_footprint']), df['building_footprint'] *0.9, df['roofarea_est']*0.9)  
    # ECM No. 17: Energy Management System 
    df['Brattle_17_UpFrontCost'] = cnst.deflate_2020_2024 * 1.39 *  df[f'Brattle_17_Electricity_Reduction_kBtu'] / cnst.kBtu_per_kWh
    return df 

def calculate_commercial_energy_impact(df, year):
    # Clarification: values are from published PDF online version of Carbon Trading Study by Brattle Group
    # https://www.brattle.com/insights-events/publications/carbon-trading-for-new-york-citys-building-sector-report-of-the-local-law-97-carbon-trading-study-group-to-the-new-york-city-mayors-office-of-climate-and-sustainability/
    # ECM No. 1: Boiler Improvements   
    # NA after electrification. 
    reduction_factor = np.where(df['Penalty_2024'] > 0, 0.3, 0.2)  
    for fuel_type in cnst.fossil_fuel_types:
        df[f'Brattle_1_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] * reduction_factor
        # No reduction after electrification. 

    # ECM No. 3: Commercial Electrical Appliance Efficiency 
    df[f'Brattle_3_Electricity_Reduction_kBtu{year_label(year)}'] = df['share_of_Electricity_used_for_Other'] * df['Elec_kBtu'] * 0.05

    # ECM No. 4: Commercial Lighting Efficiency 
    reduction_factor = np.where(df['CalculaGFA'] > 500000, 0.15 * 0.8, 0.15 ) 
    df[f'Brattle_4_Electricity_Reduction_kBtu{year_label(year)}'] = df[f'share_of_Electricity_used_for_Lighting'] * df['Elec_kBtu'] * reduction_factor

    # Note: electrical upgrades may be required for ECMs 5, 6, and 7. 
    # We use cost estimates from the RCG New York Building Electrification and Decarbonization Costs, which finds a cost of $0.1-$0.4/sqft for electrical upgrades.
    # We apply these costs in the decision model rather than this stage, because that cost only applies to the first measure added. 
    # ECM No. 5: Electrify Cooking
    df[f'Brattle_5_Natural Gas_Reduction_kBtu{year_label(year)}'] = df[f'share_of_Natural Gas_used_for_Cooking'] * df['NGas_kBtu']
    df[f'Brattle_5_Electricity_Reduction_kBtu{year_label(year)}'] = -0.61*df[f'Brattle_5_Natural Gas_Reduction_kBtu{year_label(year)}'] # Increase in electricity  

    # ECM No. 6: Electrify Space Heating 
    for fuel_type in cnst.fuel_types:
        df[f'Brattle_6_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}']
    total_reduction = np.sum([df[f'Brattle_6_{fuel_type}_Reduction_kBtu{year_label(year)}'] for fuel_type in cnst.fuel_types], axis=0)
    df[f'Brattle_6_electrified_heating{year_label(year)}'] = -80/250*(1 - 0.3) * total_reduction # Increase in electricity 
    df[f'Brattle_6_Electricity_Reduction_kBtu{year_label(year)}'] += df[f'Brattle_6_electrified_heating{year_label(year)}']
    # Note: source is unclear if cost is proportional to original heating demand or end-state heating demand. We are using original 

    # ECM No. 7: Electrify DHW
    for fuel_type in cnst.fossil_fuel_types:
        df[f'Brattle_7_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]]
    total_reduction = np.sum([df[f'Brattle_7_{fuel_type}_Reduction_kBtu{year_label(year)}'] for fuel_type in cnst.fossil_fuel_types], axis=0)
    df[f'Brattle_7_electrified_heating{year_label(year)}'] = -0.41 * total_reduction # Increase in electricity   
    df[f'Brattle_7_Electricity_Reduction_kBtu{year_label(year)}'] += df[f'Brattle_7_electrified_heating{year_label(year)}'] 

    # ECM No. 9: Water Submetering 
    # Flag: need separate calculation after electrification. 
    for fuel_type in cnst.fuel_types:
        df[f'Brattle_9_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Service Water Heating'] * df[cnst.fuel_type_crosswalk[fuel_type]] * 0.2 

    # ECM No. 9: after electrification (ECM 7)
    df[f'Electrified_Brattle_9_Electricity_Reduction_kBtu{year_label(year)}'] = -df[f'Brattle_7_electrified_heating{year_label(year)}'] * 0.2    

    # ECM No. 10: Partially Electrify Steam Cooling
    df[f'Brattle_10_Steam_Reduction_kBtu{year_label(year)}'] = df[f'share_of_Steam_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_Stm_kBtu{year_label(year)}']  * 0.1 
    df[f'Brattle_10_Electricity_Reduction_kBtu{year_label(year)}'] = -0.03 * cnst.kBtu_per_kWh * df[f'Brattle_10_Steam_Reduction_kBtu{year_label(year)}'] #.03 kWh electricity per kBtu replace

    # ECM No. 11: Fully Electrify Steam Cooling 
#     Note: this should only be applied after ECM 10. Therefore, this is the difference between the original values
    df[f'Brattle_11_Steam_Reduction_kBtu{year_label(year)}'] = df[f'share_of_Steam_used_for_Space Cooling{year_label(year)}'] * df[f'Adjusted_Stm_kBtu{year_label(year)}'] * 0.9 
    df[f'Brattle_11_Electricity_Reduction_kBtu{year_label(year)}'] = -0.03 * cnst.kBtu_per_kWh * df[f'Brattle_11_Steam_Reduction_kBtu{year_label(year)}'] #.03 kWh electricity per kBtu replace

    # ECM No. 12: Roof Insulation and Air Sealing
    reduction_factor = np.where(df['PropertyClass'] == 'Commercial', 0.03, 0.04)
    for fuel_type in cnst.fuel_types:
        df[f'Brattle_12_{fuel_type}_Reduction_kBtu{year_label(year)}'] = df[f'share_of_{fuel_type}_used_for_Space Heating{year_label(year)}'] * df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}{year_label(year)}'] * reduction_factor

    # ECM No. 12 after electrification:
    df[f'Electrified_Brattle_12_Electricity_Reduction_kBtu'] = -df[f'Brattle_6_electrified_heating{year_label(year)}'] * reduction_factor

    # ECM No. 17: Energy Management System 
    reduction_factor = np.where(df['Penalty_2024'] > 0, 0.1, 0.09)
    df[f'Brattle_17_Electricity_Reduction_kBtu{year_label(year)}'] = df[f'Adjusted_Elec_kBtu{year_label(year)}'] * reduction_factor
    return df 