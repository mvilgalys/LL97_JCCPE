#Importing the necessary libraries
import sys 
import os
sys.path.append(os.path.relpath("../lib/"))
import common_functions as cf
import constants as cnst

import requests
import timeit
proxies = {
   'http': 'http://10.224.0.153:8080',
   'https': 'http://10.224.0.153:8080',
    'ftp':'http://10.224.0.153:8080'
}
def my_write(url, outfile):
    if os.path.exists(outfile):
        return 
    else:
        r = requests.get(url, proxies=proxies)
        open(outfile, 'wb').write(r.content)
# wget.download("https://www.google.com")
import pandas as pd
pd.set_option('chained_assignment',None)
pd.set_option('display.max_columns', None)
from warnings import simplefilter
simplefilter(action="ignore", category=pd.errors.PerformanceWarning)
import numpy as np
import re
import os
from IPython.display import display
import numpy_financial as npf


incentives = pd.read_csv(cnst.Step3_in + 'incentives.csv')
cf.string2num(incentives, 'Incentive')
brattle_incentives = incentives.dropna(subset = 'Brattle ECM').copy()
brattle_incentives['Brattle ECM'] = brattle_incentives['Brattle ECM'].astype(str).str.split(";|,|:|&")
brattle_incentives = brattle_incentives.explode('Brattle ECM').reset_index(drop=True)
brattle_incentives['Incentive'] = brattle_incentives.apply(lambda x: x.Incentive * cnst.convert_unit_dict[str(x.Unit).lower()] \
                                                           if str(x.Unit).lower() in cnst.convert_unit_dict else x.Incentive, axis=1)
brattle_incentives['Unit'] = brattle_incentives.apply(lambda x: 'kbtu' if str(x.Unit).lower() in cnst.convert_unit_dict else str(x.Unit).lower(), axis=1)
cadence_incentives = incentives.dropna(subset = 'Cadence ECM').copy()
cadence_incentives['Cadence ECM'] = cadence_incentives['Cadence ECM'].astype(str).str.split(";|,|:|&")
cadence_incentives = cadence_incentives.explode('Cadence ECM').reset_index(drop=True)
cadence_incentives['Incentive'] = cadence_incentives.apply(lambda x: x.Incentive * cnst.convert_unit_dict[str(x.Unit).lower()] \
                                                           if str(x.Unit).lower() in cnst.convert_unit_dict else x.Incentive, axis=1)
cadence_incentives['Unit'] = cadence_incentives.apply(lambda x: 'kbtu' if str(x.Unit).lower() in cnst.convert_unit_dict else str(x.Unit).lower(), axis=1)
CRC_incentives = incentives.dropna(subset = 'CRC ECM').copy()
CRC_incentives['CRC ECM'] = CRC_incentives['CRC ECM'].astype(str).str.split(";|,|:|&")
CRC_incentives = CRC_incentives.explode('CRC ECM').reset_index(drop=True)
CRC_incentives['Incentive'] = CRC_incentives.apply(lambda x: x.Incentive * cnst.convert_unit_dict[str(x.Unit).lower()] \
                                                           if str(x.Unit).lower() in cnst.convert_unit_dict else x.Incentive, axis=1)
CRC_incentives['Unit'] = CRC_incentives.apply(lambda x: 'kbtu' if str(x.Unit).lower() in cnst.convert_unit_dict else str(x.Unit).lower(), axis=1)

# tax_dataset = pd.read_csv(cnst.Abatement_in + 'AV_with_annual_abatement.csv')

def get_tax_rate(property_tax_class):
    """
    Tax rate depending on property tax class 
    """
    if (len(str(property_tax_class)) == 0) or (str(property_tax_class) == 'nan'):
        return np.nan 
    property_tax_class = str(property_tax_class)[0]
    match int(property_tax_class):
        case 1:
            return .20085
        case 2:
            return .12502
        case 3:
            return .12094
        case 4:
            return .10592
        case _: 
            return np.nan 
# Class 1 - 20.085%
  
# Class 2 - 12.502%
  
# Class 3 - 12.094%
   
# Class 4 - 10.592%
def get_J_51_eligible(emissions):
    emissions['J_51_used'] = False
    emissions['tax_rate'] = emissions.CURTAXCLASS.apply(get_tax_rate)
    for year in range(2023, 2051):
        # 3% annual growth rate assumption from OMB Tax Policy unit 
        emissions[f'J_51_eligible_{year}'] = (emissions['CURTXBTOT'] * 1.03**(year - 2023) - emissions['CURTXBEXTOT']) * emissions.tax_rate
        emissions[f'J_51_eligible_{year}'] = emissions[f'J_51_eligible_{year}'].fillna(0)
    return emissions 

ICAP = pd.read_excel(cnst.Step3_in + 'ICAP_Properties_v2.xlsx', sheet_name='Sheet1')
ICAP['most_recent_ICAP'] = cnst.base_year 
ICAP = ICAP.drop_duplicates(subset='BBL',keep='first')

def get_applicability(df, applicability):
    match applicability:
        case 'Multifamily':
            eligible = df['PropertyClass'].str.lower().str.contains('family')
        case 'Multifamily - Low Income':
            eligible = df.pathway.isin([1,2,3])
        case 'Commercial and Industrial':
            eligible = ~df['PropertyClass'].str.lower().str.contains('family')
        case 'Commercial/Industrial':
            eligible = ~df['PropertyClass'].str.lower().str.contains('family')
        case '2035 Compliance pathway':
            eligible = df['pathway'] == 2
        case 'Commercial':
            eligible = ~df['PropertyClass'].str.lower().str.contains('family')
        case 'Multifamily <=  50 DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'] <= 50)
        case 'Multifamily <=  100 DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'] <= 100)
        case 'Multifamily >  100 DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'] > 100)
        case 'Multifamily 10-19DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'].isin(range(10,20)))
        case 'Multifamily 20-40DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'].isin(range(20,41)))
        case 'Multifamily 41-99DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'].isin(range(41,100)))
        case 'Multifamily 100-249DU':
            eligible = (df['PropertyClass'].str.lower().str.contains('family')) & (df['unitsres'].isin(range(100,250)))
        case _:
            eligible = np.zeros(len(df))
    return eligible
# Note: need to adjust weatherization assistance program incentives. These should 

weatherization_borough_lookup = {'MANHATTAN':4115039,
                                 'BRONX':4725630,
                                 'BROOKLYN':6653286,
                                 'QUEENS':4386041,
                                 'STATEN ISLAND':815000 
}

def calculate_incentives(df, ecm, year):
    ecm_no_prefix = str(ecm).replace('Electrified_','')
    relevant_ecms = brattle_incentives[brattle_incentives['Brattle ECM'] == ecm_no_prefix.replace('Brattle_','')]
    relevant_ecms = pd.concat([relevant_ecms, cadence_incentives[cadence_incentives['Cadence ECM'] == ecm_no_prefix.replace('Cadence_','')]])
    relevant_ecms = pd.concat([relevant_ecms, CRC_incentives[CRC_incentives['CRC ECM'] == ecm_no_prefix.replace('CRC_','')]])
    relevant_ecms = relevant_ecms[~(relevant_ecms['Application Deadline'] < year)]
    for label in [f'incentive_{ecm}_{year}_{agency}' for agency in cnst.incentive_sources]:
        df[label] = 0 
    for _, row in relevant_ecms.iterrows():
        label = f'incentive_{ecm}_{year}_{row.Agency}'
        eligible = get_applicability(df, row['Applicability'])
        match row['Unit']:
            case 'du':
                amount = row['Incentive'] * df['unitsres'].fillna(0)
            case 'kbtu':
                total_kbtu_reduction = df[[f'{ecm}_{fuel_type}_Reduction_kBtu_{year}' for fuel_type in cnst.fuel_types]].sum(axis=1)
                amount = row['Incentive'] * total_kbtu_reduction
            case 'sf':
                amount = row['Incentive'] * df['bldgarea']
            case 'system':
                amount = row['Incentive']
            case 'tank':
                amount = row['Incentive'] * np.where(df.numfloors <3, df['unitsres'], 
                                                                df['unitsres'] / 4  )# Source: Cadence calculations about number of units needed for building 
            case _:
                amount = 0

        eligible_amount = eligible * np.maximum(amount,0)
        match str(row['Limit']).lower():
            case 'lesser of $1m/project or 50% of project costs':
                adjusted_amount = np.minimum(eligible_amount, np.minimum(1e6, 0.5*df[f'{ecm_no_prefix}_UpFrontCost']))
            case '100% of project cost':
                adjusted_amount = np.minimum(eligible_amount, df[f'{ecm_no_prefix}_UpFrontCost'])
            case '$1m':
                adjusted_amount = np.minimum(eligible_amount, 1e6)
            case 'lesser of $1m/project or 85% of project costs':
                adjusted_amount = np.minimum(eligible_amount, np.minimum(1e6, 0.85*df[f'{ecm_no_prefix}_UpFrontCost']))
            case 'lesser of $3m or 50% per market rate project or 75%  for low- or\nmedium-income (lmi) projects':
                adjusted_amount = np.minimum(eligible_amount, np.minimum(3e6, 0.5*df[f'{ecm_no_prefix}_UpFrontCost']))
            case '$12.5m':
                adjusted_amount = np.minimum(eligible_amount, 12.5e6)
            case '50% of the total cost of the rtem system':
                adjusted_amount = np.minimum(eligible_amount, 0.5*df[f'{ecm_no_prefix}_UpFrontCost'])
            case 'lookup_dict':
                # Borough-specific caps for funding. 
                adjusted_amount = np.minimum(eligible_amount, df['Borough'].apply(lambda x: weatherization_borough_lookup[x]))
            case _:
                adjusted_amount = eligible_amount
        df[label] += adjusted_amount
    return df 