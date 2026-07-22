#Importing the necessary libraries
import os
import requests
import timeit
import sys 
sys.path.append(os.path.relpath("../lib/"))
import common_functions as cf
import constants as cnst
import pandas as pd
pd.set_option('chained_assignment',None)
pd.set_option('display.max_columns', None)
from warnings import simplefilter
simplefilter(action="ignore", category=pd.errors.PerformanceWarning)
import numpy as np
import re
from IPython.display import display
import numpy_financial as npf
from ast import literal_eval

# # Load median income dataframe - for merging with 97 model output 
# median_income = pd.read_csv(cnst.Step5_in + 'ACSST5Y2023.S1903-Data.csv')
# median_income = median_income[['GEO_ID','S1903_C03_001E']]
# median_income = median_income.rename(columns={'S1903_C03_001E':'MedianHouseholdIncome'})
# median_income['CensusTract_GEOID'] = median_income['GEO_ID'].apply(lambda x: str(x).split('US')[-1])
# median_income['CensusTract_GEOID'] = cf.string2num(median_income, 'CensusTract_GEOID').replace(0, np.nan)
# median_income['MedianHouseholdIncome'] = cf.string2num(median_income, 'MedianHouseholdIncome').replace(0, np.nan)
# median_income = median_income.dropna()

def get_units_converter(fuel_type):
    # Get converter to go from kBtu to the target unit for CORE 
    match fuel_type:
        case 'Electricity':
            units = 'kWh'
            converter = 3.412
        case 'Natural Gas':
            units='SCF'
            converter = 1.0773
        case 'Fuel Oil':
            units = 'gal'
            converter = 139.380001
        case '#4 Fuel Oil':
            units='gal'
            converter = 147.459998
        case 'Steam':
            units='kg'
            # Conversion here comes directly from published Inventory
            # https://climate.cityofnewyork.us/initiatives/nyc-greenhouse-gas-inventories/
            # Consumption: 6.5 MMBtu / 2.1bn kg residential, 12.0 MMBtu / 3.8bn kg commercial 
            converter = (6.5 + 12) / (2.1 + 3.8)
    return units, converter 

def format_output(raw_output ):
    raw_output['Borough'] = raw_output['Borough_Code'].apply(cf.borough_lookup)
    raw_output = raw_output[raw_output.pathway <= 3] # Exclude government properties 
    raw_output['Scenario'] = np.where(raw_output.pathway == 3, '321_properties', '320_properties')
    raw_output['Scenario'] = np.where(raw_output.Program == 'HPD_SDG', 'HPD_SDG',
                                            np.where(raw_output.Program == 'PACT_not97', 'NYCHA_PACT', raw_output['Scenario']))
    raw_output['City Action'] = np.where(raw_output.Program == 'HPD_SDG', 'HPD_SDG',
                                            np.where(raw_output.Program == 'PACT_not97', 'NYCHA_PACT', 'LL97'))
    raw_output['City Action'] = np.where(raw_output['Program'] == '321_Properties_Counterfactual', '321_treated_as_320', raw_output['City Action'])
    formatted_output = None 

    for fuel_type in cnst.fuel_types:
        output_copy = raw_output.copy()
        units, converter = get_units_converter(fuel_type)
        
        most_recent_year_found = 2024 
        next_year_found = 2030 
        for year in range(cnst.base_year, 2051):
            if year < cnst.base_year: 
                output_copy[f'{year}_reduction'] = 0
            else:
                # Need to add special case here for 2026 delayed properties. 
                reduction_field = f'EnergyReduction_{fuel_type}_{year} (kBtu)' 
                if reduction_field in output_copy:
                    most_recent_year_found = year 
                    next_year_found = cnst.years_list[cnst.years_list.index(year)+1] if year < 2050 else 2050 

                reduction_most_recent_year = f'EnergyReduction_{fuel_type}_{most_recent_year_found} (kBtu)' 
                reduction_next_year = f'EnergyReduction_{fuel_type}_{next_year_found} (kBtu)' 
                if year < 2050: # terminal forecast year 
                    output_copy[f'{year}_reduction'] = -(output_copy[reduction_most_recent_year] + \
                                                     (year - most_recent_year_found) / (next_year_found - most_recent_year_found ) *\
                                                         (output_copy[reduction_next_year] - output_copy[reduction_most_recent_year]) ) / converter 
                else: 
                    output_copy[f'{year}_reduction'] = -output_copy[reduction_most_recent_year] / converter
                if (year < 2026): 
                    # 2-year delayed properties: don't line up with other time periods. 
                    output_copy[f'{year}_reduction'] = np.where(output_copy['pathway'] == 1, 0, output_copy[f'{year}_reduction'])
            output_copy[f'{year}_total_consumption'] = output_copy[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}_{most_recent_year_found}'] / converter + output_copy[f'{year}_reduction']
            ghg_coefficient_lookup = cnst.fuel_type_crosswalk[fuel_type] if fuel_type != 'Fuel Oil' else 'Oil2_kBtu'
            output_copy[f'{year}_total_emissions'] = output_copy[f'{year}_total_consumption'] * converter *\
                cnst.ghg_coefficient.set_index('Energy_Type_API').loc[ghg_coefficient_lookup][f'{most_recent_year_found}_coeff']
        output_copy['Source'] = fuel_type
        output_copy['Units'] = units 
        formatted_output = pd.concat([formatted_output, output_copy])
    FO = formatted_output[formatted_output.Source == 'Fuel Oil'].copy()
    FO2_ratio = FO['Oil2_kBtu'] / (FO['Oil2_kBtu'] + FO['Oil4_kBtu'])
    FO2 = FO.copy()
    FO4 = FO.copy()
    FO2.Source = '#2 Fuel Oil'
    FO4.Source = '#4 Fuel Oil'
    for year in range(cnst.base_year, 2051):
        FO2[f'{year}_reduction'] = FO2[f'{year}_reduction'] * FO2_ratio
        FO4[f'{year}_reduction'] = FO4[f'{year}_reduction'] * (1 - FO2_ratio)
        FO2[f'{year}_total_consumption'] = FO2[f'{year}_total_consumption'] * FO2_ratio
        FO2[f'{year}_total_emissions'] = FO2[f'{year}_total_emissions'] * FO2_ratio
        FO4[f'{year}_total_consumption'] = FO4[f'{year}_total_consumption'] * (1 - FO2_ratio)
        FO4[f'{year}_total_emissions'] = FO4[f'{year}_total_emissions'] * (1 - FO2_ratio)
    formatted_output = pd.concat([formatted_output[formatted_output.Source != 'Fuel Oil'], FO2, FO4])
    return formatted_output

def get_emissions_and_consumption(formatted_output):
    total_amounts_labels_order = ['Scenario','Source','Units'] + [f'{year}_total_emissions' for year in range(cnst.base_year, 2051)] + \
                    [f'{year}_total_consumption' for year in range(cnst.base_year, 2051)]
    summary_totals = formatted_output[total_amounts_labels_order].groupby(['Scenario','Source','Units']).sum().reset_index()
    scenarios = summary_totals.Scenario.unique()
    for scenario in scenarios:
        subset = summary_totals[(summary_totals['Scenario'] == scenario)].copy()[[f'{year}_total_emissions' for year in range(cnst.base_year, 2051)]]
        subset_sum = subset[[f'{year}_total_emissions' for year in range(cnst.base_year, 2051)]].sum() / 1e6
        subset_sum['Borough'] = 'TOTAL'
        subset_sum['Scenario'] = scenario
        subset_sum['Source'] = 'TOTAL'
        subset_sum['Units'] = 'Million Tons CO2e'
        summary_totals.loc[len(summary_totals.index)] = subset_sum
    # summary_totals.to_csv(f'../outputs/total_generation_{output_fp_base}.csv', index=False)
    return summary_totals 

def get_compliance_rates(formatted_output, raw_output):
    emissions_after_ECMs = formatted_output[formatted_output.Scenario == '320_properties'][['BBL'] + [f'{year}_total_emissions' for year in cnst.years_list + ['2026']]].groupby('BBL').sum()
    emissions_fields = [f'Emissions_{year}' for year in cnst.years_list] + \
                                [f'Adjusted_Emissions_{year}' for year in cnst.years_list] + [f'Emissions_limit_{year}' for year in cnst.years_list]
    emissions_output = raw_output.copy()[['BBL', 'pathway'] + emissions_fields]
    emissions_output = pd.merge(emissions_output, emissions_after_ECMs, left_on='BBL', right_index=True, how='right')
    compliant_fields = []
    for year in cnst.years_list:
        emissions_output[f'initially_compliant_{year}'] = emissions_output[f'Emissions_{year}'] <= emissions_output[f'Emissions_limit_{year}']
        emissions_output[f'Adjusted_compliant_{year}'] = emissions_output[f'Adjusted_Emissions_{year}'] <= emissions_output[f'Emissions_limit_{year}']
        emissions_output[f'ECM_compliant_{year}'] = emissions_output[f'{year}_total_emissions'] <= emissions_output[f'Emissions_limit_{year}']
        compliant_fields += [f'initially_compliant_{year}', f'Adjusted_compliant_{year}', f'ECM_compliant_{year}']
        if year < 2035: 
            for field in [f'initially_compliant_{year}', f'Adjusted_compliant_{year}', f'ECM_compliant_{year}']:
                emissions_output[field] = np.where(emissions_output['pathway'] < 2, emissions_output[field], np.nan)
        if year == 2024: 
            for field in [f'ECM_compliant_{year}']:
                emissions_output[field] = np.where(emissions_output['pathway'] == 1, 
                                                emissions_output[f'2026_total_emissions'] <= emissions_output[f'Emissions_limit_{year}'], emissions_output[field])
    compliance_summary = emissions_output[compliant_fields].mean()
    total_emissions_summary = emissions_output[emissions_fields + [f'{year}_total_emissions' for year in cnst.years_list]].sum()
    overall_summary = pd.concat([total_emissions_summary, compliance_summary])
    return overall_summary 


def get_COMET_adjustor(scenario):
    COMET_labels =  ['REF','REF_IRA','REF_IRA_LSR','REF_IRA_LSR_CLCPA']
    if scenario in range(len(COMET_labels)):
        scenario_label = COMET_labels[scenario]
    else: 
        scenario_label = scenario
    fp = cnst.Step5_in + 'COMET_out/' + scenario_label + '.xlsx'
    COMET_adjustor = pd.read_excel(fp, sheet_name='Bldg_EUI_Calculation')
    COMET_adjustor = COMET_adjustor[COMET_adjustor.Sector.str.contains('Adj')]
    COMET_adjustor = COMET_adjustor[['Sector'] + list(np.arange(2025, 2051, 5))]
    def interpolate_column(x, COMET_adjustor):
        if x in COMET_adjustor: 
            COMET_adjustor[str(x) + '_adjustor'] = COMET_adjustor[x]
            return COMET_adjustor
        nearest_field = int(x / 5) * 5 
        next_field = nearest_field + 5
        interpolated = COMET_adjustor[nearest_field] + (x - nearest_field) / 5  * (COMET_adjustor[next_field] - COMET_adjustor[nearest_field]) 
        COMET_adjustor[str(x) + '_adjustor'] = interpolated
        return COMET_adjustor 
    for x in np.arange(2025, 2051):
        COMET_adjustor = interpolate_column(x, COMET_adjustor)
    for x in [cnst.base_year]:
        COMET_adjustor[str(x) + '_adjustor'] = COMET_adjustor[2025]
    COMET_adjustor = COMET_adjustor[['Sector'] + [str(x) + '_adjustor' for x in list(np.arange(cnst.base_year, 2051, 1))]]
    return COMET_adjustor

def adjust_for_COMET(formatted_output, COMET_scenario):
    if COMET_scenario is None:
        summary = formatted_output[['City Action','Source','Units'] + [f'{year}_reduction' for year in range(cnst.initial_forecast_year, 2051)]].groupby(['City Action','Source','Units']).sum().reset_index()
        return summary.rename(columns=lambda x: x.replace('_reduction',''))
    formatted_output['MF'] = formatted_output.PropertyClass.str.contains('amily')
    fuel_crosswalk = {'#2 Fuel Oil':'FO', '#4 Fuel Oil':'FO','Electricity':'Elec', 'Natural Gas':'NG','Steam':'Steam'}
    labels_order = ['City Action','MF','Source','Units'] + [f'{year}_total_consumption' for year in range(cnst.base_year, 2051)]
    COMET_adjustor = get_COMET_adjustor(COMET_scenario)
    summary = formatted_output[labels_order].groupby(['City Action','MF','Source','Units']).sum().reset_index()
    summary['Sector'] = summary.apply(lambda x: fuel_crosswalk[x.Source] + ' Adj: Old ' + ('Residential' if x.MF else 'Commercial'), axis=1)
    summary=summary.merge(COMET_adjustor, on='Sector', how='left')
    for year in range(cnst.base_year, 2051):
        summary[f'{year}_adjusted_consumption'] = summary[f'{cnst.base_year}_total_consumption'] * summary[f'{year}_adjustor']
        summary[f'{year}'] = summary[f'{year}_total_consumption'] - summary[f'{year}_adjusted_consumption']
    CORE_labels_order = ['City Action','Source','Units'] + [f'{year}' for year in range(cnst.initial_forecast_year, 2051)]    
    core_output = summary[CORE_labels_order].groupby(['City Action','Source','Units']).sum().reset_index()
    return core_output