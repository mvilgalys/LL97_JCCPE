import pandas as pd
import numpy as np

Step1_in = '../Step1_Emissions/Inputs/'
Step1_out = '../Step1_Emissions/Outputs/'
Step2_in = '../Step2_EnergyUse/Inputs/'
Step2_out = '../Step2_EnergyUse/Outputs/'
Step3_in = '../Step3_Retrofits/Inputs/'
Step3_out = '../Step3_Retrofits/Outputs/'
Step4_in = '../Step4_Decisions/Inputs/'
Step4_out = '../Step4_Decisions/Outputs/'
Step5_in = '../Step5_Output/Inputs/'
Step5_out = '../Step5_Output/Outputs/'
HPD_SDG_in = '../HPD_SDG/Inputs/'
HPD_SDG_out = '../HPD_SDG/Outputs/'
Abatement_in = '../Abatement/Inputs/'
Abatement_out = '../Abatement/Outputs/'
Core_outputs = '../../Outputs/for_Core/'

base_year = 2024 # Update annually 
initial_forecast_year = base_year + 1

# Fuel oil emissions factors from  https://www.epa.gov/sites/default/files/2020-09/documents/1.3_fuel_oil_combustion.pdf
# Natural gas emissions factors from https://www.epa.gov/sites/default/files/2020-09/documents/1.4_natural_gas_combustion.pdf
EF_FuelOilNo2_pounds_per_thousand_gallons = {
    'SO2':142 * .0015, # max sulfur content by weight in nyc, per https://www.nyc.gov/assets/dep/downloads/pdf/air/local-law-43-biodiesel-fuel-requirement.pdf 
    'PM2.5':2 + 1.3, # Total PM: filterable + condensible 
      'NOx':24, 'VOC':0.34 # using non-methane TOC here 
}
EF_NaturalGas_pounds_per_million_SCF = {
    'NOx':140, 'PM2.5':7.6, 'SO2':0.6, 'VOC':5.5, }
# Conversion factors from https://www.epa.gov/sites/default/files/2020-11/documents/appa.pdf 
pounds_per_metric_ton = 2200
kbtu_per_SCF_natural_gas = 1.050 
kbtu_per_gallon_distillate = 140
EF_NaturalGas_tons_per_kBtu = {key: pounds_per_million_SCF / pounds_per_metric_ton / 1e6 / kbtu_per_SCF_natural_gas for key, pounds_per_million_SCF in EF_NaturalGas_pounds_per_million_SCF.items()}

EF_FuelOil_tons_per_kBtu = {key: pounds_per_thousand_gallons / pounds_per_metric_ton / 1e3 / kbtu_per_gallon_distillate for key, pounds_per_thousand_gallons in EF_NaturalGas_pounds_per_million_SCF.items()}



use_types = ['space heating','Domestic Hot water',
 'space cooling','ventilation','Lighting','Conveyance',
 'Process Loads','Plug loads/misc']# ,'other']
non_heating_use_types = ['space cooling','ventilation','Lighting','Conveyance',
 'Process Loads','Plug loads/misc']# ,'other']
heating_use_types = ['space heating','Domestic Hot water',]
years_list = [2024, 2030, 2035, 2040, 2050]
fuel_types = ['Electricity','Natural Gas','Fuel Oil','Steam']
fossil_fuel_types = ['Natural Gas','Fuel Oil','Steam']
fossil_use_types = ['Space Heating', 'Space Cooling', 'Service Water Heating', 'Cooking', 'Other']
fuel_type_crosswalk = {'Electricity':'Elec_kBtu','Natural Gas':'NGas_kBtu','Fuel Oil':'Distil_kBtu','Steam':'Stm_kBtu'}
fuel_type_emissions_coef_crosswalk = {'Electricity':['Elec_kBtu'],
                                'Natural Gas':['NGas_kBtu'],
                            'Fuel Oil':['Oil2_kBtu', 'Oil4_kBtu'],
                                      'Steam':['Stm_kBtu']}
cost_label_crosswalk = {'Electricity':'Elec','Natural Gas':'NG','Fuel Oil':'FO','Steam':'Steam',}


# Note: these values now come from NYSERDA. 
# https://www.nyserda.ny.gov/About/Publications/Energy-Analysis-Reports-and-Studies/Weather-Data/Monthly-Cooling-and-Heating-Degree-Day-Data#NewYorkCity
# Values match the most recent LL84 data available; should be updated to account for climate change. 

HDD_2024 = 4587
CDD_2024 = 1055
# Baseline HDD/CDD: 2024 values 
HDD = HDD_2024                              # 2023 heating degree days for NYC 
CDD = CDD_2024                              # 2023 cooling degree days for NYC 
"""
HDD/CDD projections from 2023 forecast developed for New York Panel on Climate Change 
Median (50th percentile) values for New York City are used 
https://nysclimateimpacts.org/wp-content/uploads/2023/09/Appendix-Projections_Tables.pdf
"""
HDD_2030s = 3963
CDD_2030s = 1627
HDD_2040s = 3769
CDD_2040s = 1736
HDD_2050s = 3569
CDD_2050s = 1893
HDD_lookup={2023: HDD, 2024:HDD_2024, 2030:HDD_2030s, 2035:HDD_2030s, 2040:HDD_2040s, 2050:HDD_2050s}
CDD_lookup={2023: CDD, 2024:CDD_2024, 2030:CDD_2030s, 2035:CDD_2030s, 2040:CDD_2040s, 2050:CDD_2050s}

# Deflator values from Minneapolis Fed: https://www.minneapolisfed.org/about-us/monetary-policy/inflation-calculator 
# Accessed 6/26/2024
deflate_2014_2023 = 1.29 
deflate_2020_2023 = 1.18
deflate_2021_2023 = 1.12
deflate_2022_2023 = 1.04
deflate_2014_2024 = 1.33 
deflate_2020_2024 = 1.21
deflate_2021_2024 = 1.16
deflate_2022_2023 = 1.07
ecm_list  = [f'Brattle_{x}' for x in [1, 3, 4, 5, 6, 7, 9, 10, 11, 12, 17]] 
ELECTRIFICATION_READINESS = 'Electrification_Readiness'
ecm_list += ['PECM','Electrified_PECM_DHW','Electrified_PECM_SH','Electrified_PECM_DHW_SH',
              'Electrified_Brattle_1','Electrified_Brattle_9', 'Electrified_Brattle_12', ELECTRIFICATION_READINESS]
cadence_measures = ['common_area_lighting','led_lamps_in_unit','refrigerators',]


all_cadence = cadence_measures #  + cadence_with_electrification
all_cadence = [f'Cadence_{x}' for x in all_cadence]#  + [f'Electrified_Cadence_{x}' for x in cadence_with_electrification]
CRC_measures = ['CRC_TRVs','CRC_Low-Flow_Fixtures','CRC_Steam_Traps','CRC_Boiler_Controls',
                'CRC_Heat_Pump_Space_Heating','CRC_Heat_Pump_DHW',
                'CRC_Efficient_Windows','CRC_Roof_Insulation','CRC_Wall_Insulation']
CRC_with_electrification = ['CRC_TRVs','CRC_Low-Flow_Fixtures','CRC_Steam_Traps','CRC_Boiler_Controls',
                            'CRC_Efficient_Windows','CRC_Roof_Insulation','CRC_Wall_Insulation']
all_CRC = CRC_measures + ['Electrified_' + x for x in CRC_with_electrification]
SH_electrified_measures = ['CRC_TRVs','CRC_Steam_Traps','CRC_Boiler_Controls',
                            'CRC_Efficient_Windows','CRC_Roof_Insulation','CRC_Wall_Insulation', 'Brattle_1','Brattle_12'] + \
                            ['Cadence_' + x for x in ['smart_thermostatic_radiator_enclosure',
                    'trvs_op_comp_package', 'insulation_roof','insulation_walls',
                    'master_venting','ventilation_overhaul','smart_thermostat','window_replacement',
                    'ems', ]]
DHW_electrified_measures= ['CRC_Low-Flow_Fixtures','Cadence_low_flow_fixtures','Brattle_9']
ecm_list += all_cadence
ecm_list += all_CRC
# penalty fee of $268 for every tCo2e over the limit
fee_per_tco2e = 268
discount_rate = 0.065 
decision_horizon = 15

EFFICIENCY_OF_FUELHEAT = 0.82  # default tuned efficiency of the fuel-fired heating system. #//NOTE (AR) 80-82 are standard re: ASHRAE 90.1.
EFFICIENCY_OF_HEATPUMP = 2.4 # default efficiency for new cold-climate heat pump 

meters_squared_per_sqft = 10.7639

ghg_coefficient = pd.read_csv(Step1_in + 'Energy_Coeffs.csv')
# year_coeff = input('What year coefficient would you like to run the emissions analysis on? Please enter one of these: 2024, 2030, 2035, 2040, or 2050')
# ghg_coefficient = ghg_coefficient[['Energy_Type', f'2024_coeff', 'Unit']]
kBtu_per_kWh = 3.41214
# kBtu_per_kWh = float((ghg_coefficient[ghg_coefficient['energy_use'] == 'Electricity Use - Grid Purchase (kWh)']['2024_coeff'].iloc[0] / \
#                      ghg_coefficient[ghg_coefficient['energy_use'] == 'Electricity Use - Grid Purchase (kBtu)']['2024_coeff']).iloc[0])
kBtu_per_MMBtu = 1000
kBtu_per_therm = 99.9761
NYPA_Mlbs_to_kBtu = 1.194e6 #//NOTE - IMPORTANT: For NYCHA data, Mlb is 1,000,000lb
ConEd_kBtu_per_Mlb = 1194 # from https://portfoliomanager.energystar.gov/pdf/reference/Thermal%20Conversions.pdf 
convert_unit_dict= {'kwh':1 /kBtu_per_kWh, 
                   'mmbtu':1 / kBtu_per_MMBtu,
                   'therm':1/kBtu_per_therm}
emissions_by_fuel_year = {year:\
                          {x: np.mean(ghg_coefficient[ghg_coefficient.energy_type.isin(fuel_type_emissions_coef_crosswalk[x])][f'{year}']) \
                           for x in fuel_types} for year in years_list}

ConEd_MF_Cap =  418347317.39 # Per NENY Non-LMI Base Porfolio DPS Template; all Multifamily Programs
ConEd_Commercial_Cap =   472266383.17 # Per NENY Non-LMI Base Porfolio DPS Template; all Commercial & Industrial Programs 
MF_incentive_cap = 0.5549729072328843 #  802268545/   1445599478 
# Ratio of ConEd incentives claimed in existing_programs to overall cap 
CI_incentive_cap = 0.5549729072328843 # Ratio of ConEd incentives claimed to overall cap 

REC_cost_per_tco2e = 110.4 # higher-end estimate from https://www.nyc.gov/assets/sustainablebuildings/downloads/pdfs/LL97_RECs_Policy.pdf 
#  32.01 $/MWh credit level translates to 32.01 * 69/20 = $110.4/ton CO2E in 2024-2029 compliance period 
# Assumign no REC credits will be priced below the LL97 penalty in 2030-2034 period 

NYC_median_household_income = 79713 # Median household income, from https://www.census.gov/quickfacts/fact/table/newyorkcitynewyork/PST045224

incentive_sources = ['ConEd','HCR','NYSERDA']

# No payback measures: payback period of longer than 15 years for the majority of multifamily properties. 
no_payback = ['Cadence_clean_heat_space_heating', 
 'Cadence_clean_heat_dhw',
ELECTRIFICATION_READINESS,
 'Electrified_Cadence_smart_thermostatic_radiator_enclosure',
 'Electrified_Cadence_insulation_roof',
 'Electrified_Cadence_insulation_walls',
 'Electrified_Cadence_ventilation_overhaul',
 'Electrified_Cadence_window_replacement',
 'Electrified_Cadence_low_flow_fixtures', 
 'Cadence_smart_thermostatic_radiator_enclosure',
 'Cadence_insulation_roof',
 'Cadence_insulation_walls',
 'Cadence_ventilation_overhaul',
 'Cadence_window_replacement',
 'Cadence_low_flow_fixtures',
   'CRC_Heat_Pump_Space_Heating',
 'CRC_Heat_Pump_DHW',
 'CRC_Efficient_Windows',
 'CRC_Roof_Insulation',
 'CRC_Wall_Insulation',
 'CRC_TRVs',
  'Electrified_CRC_Efficient_Windows',
 'Electrified_CRC_Roof_Insulation',
 'Electrified_CRC_Wall_Insulation',
 'Electrified_CRC_TRVs',
 ]
# Little payback measures: payback period of longer than 7 years for the majority of multifamily properties. 
little_payback  = [
 'Cadence_clean_heat_space_heating',
 'Cadence_clean_heat_dhw',
ELECTRIFICATION_READINESS,
 'Electrified_Cadence_smart_thermostatic_radiator_enclosure',
 'Electrified_Cadence_trvs_op_comp_package',
 'Electrified_Cadence_insulation_roof',
 'Electrified_Cadence_insulation_walls',
 'Electrified_Cadence_master_venting',
 'Electrified_Cadence_ventilation_overhaul',
 'Electrified_Cadence_smart_thermostat',
 'Electrified_Cadence_window_replacement',
 'Electrified_Cadence_low_flow_fixtures',
  'Cadence_smart_thermostatic_radiator_enclosure',
 'Cadence_trvs_op_comp_package',
 'Cadence_insulation_roof',
 'Cadence_insulation_walls',
 'Cadence_master_venting',
 'Cadence_ventilation_overhaul',
 'Cadence_smart_thermostat',
 'Cadence_window_replacement',
 'Cadence_low_flow_fixtures',
  'CRC_Heat_Pump_Space_Heating',
 'CRC_Heat_Pump_DHW',
 'CRC_Efficient_Windows',
 'CRC_Roof_Insulation',
 'CRC_Wall_Insulation',
 'CRC_TRVs',
  'Electrified_CRC_Efficient_Windows',
 'Electrified_CRC_Roof_Insulation',
 'Electrified_CRC_Wall_Insulation',
 'Electrified_CRC_TRVs',
 'Brattle_6','Brattle_7',
 'Brattle_12','Electrified_Brattle_12',
 'Brattle_17','Electrified_Brattle_17'
 ]
electrification = ['Cadence_clean_heat_space_heating', 
ELECTRIFICATION_READINESS,
 'Cadence_clean_heat_dhw',
    'CRC_Heat_Pump_Space_Heating',
 'CRC_Heat_Pump_DHW',
   'Brattle_6','Brattle_7',]
electrification_and_envelope = ['Cadence_clean_heat_space_heating', 
 'Cadence_clean_heat_dhw',
ELECTRIFICATION_READINESS,
 'Electrified_Cadence_insulation_roof',
 'Electrified_Cadence_insulation_walls',
 'Electrified_Cadence_window_replacement',
  'Cadence_insulation_roof',
 'Cadence_insulation_walls',
 'Cadence_window_replacement',
   'CRC_Heat_Pump_Space_Heating',
 'CRC_Heat_Pump_DHW',
 'CRC_Efficient_Windows',
 'CRC_Roof_Insulation',
 'CRC_Wall_Insulation',
  'Electrified_CRC_Efficient_Windows',
 'Electrified_CRC_Roof_Insulation',
 'Electrified_CRC_Wall_Insulation',
  'Brattle_6','Brattle_7',
 'Brattle_12','Electrified_Brattle_12',]
package_list_dict = {'no_payback':no_payback, 
                     'little_payback':little_payback,
                     'elec_envelope':electrification_and_envelope,
                     'elec':electrification
}

incentive_lookup_dict = {}
incentive_lookup_dict['CRC'] = {}
incentive_lookup_dict['Cadence'] = {}
incentive_lookup_dict['Cadence']['CRC'] = {
ELECTRIFICATION_READINESS:ELECTRIFICATION_READINESS,
'Cadence_clean_heat_space_heating':  'CRC_Heat_Pump_Space_Heating',
'Brattle_6':  'CRC_Heat_Pump_Space_Heating',
'Cadence_clean_heat_dhw': 'CRC_Heat_Pump_DHW',
'Brattle_7': 'CRC_Heat_Pump_DHW',
'Cadence_smart_thermostatic_radiator_enclosure':'CRC_TRVs',
'Cadence_insulation_roof': 'CRC_Roof_Insulation',
'Cadence_insulation_walls':'CRC_Wall_Insulation',
'Brattle_12':'CRC_Roof_Insulation',
'Cadence_window_replacement':'CRC_Efficient_Windows'
}
incentive_lookup_dict['CRC']['Cadence'] = {
ELECTRIFICATION_READINESS:ELECTRIFICATION_READINESS,
'CRC_Heat_Pump_Space_Heating':'Cadence_clean_heat_space_heating',
'CRC_Heat_Pump_DHW':'Cadence_clean_heat_dhw',
'CRC_TRVs':'Cadence_smart_thermostatic_radiator_enclosure',
'CRC_Roof_Insulation':'Cadence_insulation_roof',
'CRC_Wall_Insulation':'Cadence_insulation_walls',
'CRC_Efficient_Windows':'Cadence_window_replacement'
}

### Constants for Scenario Runs
elec_price_scenarios = [0.9, 1, 1.1, 1.2]