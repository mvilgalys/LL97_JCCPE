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



def calculate_energy_reductions(row, year, ecms_adopted):                                           
    """
    Sum of the energy reductions of all adopted ECMs, by fuel type.
    """
    for fuel_type in cnst.fuel_types:
        row[f'EnergyReduction_{fuel_type}_{year} (kBtu)'] = np.sum([row[f'{ecm}_{fuel_type}_Reduction_kBtu_{year}'] for ecm in ecms_adopted])
        if fuel_type == 'Electricity':
            row[f'EnergyReduction_NonHeating_{fuel_type}_{year} (kBtu)'] = np.sum([row[f'{ecm}_{fuel_type}_Reduction_kBtu_{year}'] for ecm in ecms_adopted if ecm in cnst.all_cadence])

def adjust_ecm_if_electrified(ecm, SH_electrified, DHW_electrified):                                              
    """
    Gets proper ECM reference for ECMs dependent on electrification.
    """
    if (ecm in ['Brattle_1', 'Brattle_12', 'Cadence_smart_thermostatic_radiator_enclosure',
                    'Cadence_trvs_op_comp_package', 'Cadence_insulation_roof','Cadence_insulation_walls',
                    'Cadence_master_venting','Cadence_ventilation_overhaul',
                    'Cadence_smart_thermostat','Cadence_window_replacement',
                    'CRC_TRVs','CRC_Steam_Traps','CRC_Boiler_Controls',
                     'CRC_Efficient_Windows','CRC_Roof_Insulation','CRC_Wall_Insulation',
                    'Cadence_ems']) and SH_electrified:
        return f'Electrified_{ecm}'
    if (ecm in ['Brattle_9', 'Cadence_low_flow_fixtures', 'CRC_Low-Flow_Fixtures']) and DHW_electrified:
        return f'Electrified_{ecm}'
    return ecm
def adjust_ecms_if_electrified(ecm_list, SH_electrified, DHW_electrified):                         

    adjusted =  [adjust_ecm_if_electrified(ecm, SH_electrified, DHW_electrified) for ecm in ecm_list]
    return list(set(adjusted))

def get_suitable_ecms(row):
    if 'amily' in row.PropertyClass:
        ecm_SH_elec = 'CRC_Heat_Pump_Space_Heating'
        ecm_DHW_elec = 'CRC_Heat_Pump_DHW'
        suitable_ecms = ['CRC_TRVs','CRC_Low-Flow_Fixtures','CRC_Steam_Traps','CRC_Boiler_Controls',
                'CRC_Efficient_Windows','CRC_Roof_Insulation','CRC_Wall_Insulation',
                'Cadence_led_lamps_in_unit','Cadence_refrigerators','Cadence_common_area_lighting']
        suitable_ecms = [ecm for ecm in suitable_ecms if (row[f'{ecm}_UpFrontCost'] > 0) and (row[f'{ecm}_2024_EnergySavingsNPV'] > 0)]
        return suitable_ecms, ecm_SH_elec, ecm_DHW_elec
    else:
        ecm_SH_elec = 'Brattle_6'
        ecm_DHW_elec = 'Brattle_7'
        prefix='Brattle_'
    suitable_ecms = [ecm for ecm in cnst.ecm_list if (prefix in ecm) and (row[f'{ecm}_2024_EnergySavingsNPV'] > 0)]
    suitable_ecms = [ecm for ecm in suitable_ecms if ecm not in [ecm_SH_elec, ecm_DHW_elec, 'PECM']]
    suitable_ecms = [ecm for ecm in suitable_ecms if 'Electrified' not in str(ecm)]
    suitable_ecms = [ecm for ecm in suitable_ecms if (row[f'{ecm}_UpFrontCost'] > 0)]
    return suitable_ecms, ecm_SH_elec, ecm_DHW_elec

def get_initial_electrification(row):
    """ 
    This determines whether the row is already electrified. 
    """
    SH_electrified = False
    DHW_electrified = False
    row['YearSpaceHeatElectrified'] = None
    row['YearDHWElectrified'] = None
    if all([row[x] == 0 for x in cnst.fuel_type_crosswalk.values()]):
        SH_electrified = True
        DHW_electrified=True
        row['YearSpaceHeatElectrified'] = 'Pre-2024'
        row['YearDHWElectrified'] = 'Pre-2024'
    return SH_electrified, DHW_electrified 

def adjust_ecms_considered(row, ecms_considered, ecms_adopted, _SH_electrified, _DHW_electrified, 
                           SH_electrified, DHW_electrified, ecm_SH_elec, ecm_DHW_elec):
    ecms_considered = adjust_ecms_if_electrified([ecm for ecm in ecms_considered if \
                                                    (ecm not in ecms_adopted) and ('Electrified_' + ecm not in ecms_adopted)],
                                                    _SH_electrified, _DHW_electrified)
    ecms_considered = [ecm for ecm in ecms_considered if (row[f'{ecm}_2024_EnergySavingsNPV'] > 0)]
    if not (cnst.ELECTRIFICATION_READINESS in ecms_adopted) and \
        (_SH_electrified or _DHW_electrified) and not (SH_electrified or DHW_electrified): 
        ecms_considered += [cnst.ELECTRIFICATION_READINESS]
    if _SH_electrified and not SH_electrified:
        ecms_considered += [ecm_SH_elec]
    if _DHW_electrified and not DHW_electrified:
        ecms_considered += [ecm_DHW_elec]
    return ecms_considered


def get_adjusted_emissions_dict(row, year, SH_electrified, DHW_electrified, ecms_adopted):         
    """
    This function returns an adjusted emissions dictionary; this adjusts for the ECMs previously adopted 
    and the beneficial electrification credit. 
    """
    consider_SH_electrified=[True] if SH_electrified else [False, True]
    consider_DHW_electrified=[True] if DHW_electrified else [False, True]
    adjusted_emissions_dict = {}
    for _SH_electrified in consider_SH_electrified:
        for _DHW_electrified in consider_DHW_electrified:
            adjusted_ecms = adjust_ecms_if_electrified(ecms_adopted, _SH_electrified, _DHW_electrified)
            adjusted_emissions_dict[_SH_electrified,_DHW_electrified] = \
                {_year: row[f'Emissions_{_year}'] - \
                    np.sum([row[f'{ecm}_{_year}_EmissionsReduction (tCO2e)'] for ecm in adjusted_ecms]) \
                    for _year in cnst.years_list}
            if (year == 2030) and (SH_electrified or DHW_electrified):
                adjusted_emissions_dict[_SH_electrified,_DHW_electrified][year] -= row['BeneficialElectrification_2030']
    return consider_SH_electrified, consider_DHW_electrified, adjusted_emissions_dict

def cost_of_electrical_upgrade(row, _SH_electrified, _DHW_electrified, new_ecms, all_ecms, already_electrified,
                               ecm_SH_elec, ecm_DHW_elec):
    if 'family' in row.PMPropType.lower():
        return 0 # multifamily calculations (from Cadence) already include electrical upgrades
    if any([x in all_ecms for x in ['Brattle_5',ecm_SH_elec, ecm_DHW_elec]]):
        return 0 # Building is already electrified 
    if already_electrified:
        return 0 # Building already paid for electrical upgrade 
    if any([x in ['Brattle_5'] for x in new_ecms]) or _SH_electrified or _DHW_electrified:
        return 0.4 * row['CalculaGFA'] # Cost of electrical upgrade
    # Cost RCG New York Building Electrification and Decarbonization Costs, which finds a cost of $0.1-$0.4/sqft for electrical upgrades. Using higher value. https://nyelectrificationfacts.com/wp-content/uploads/2022/12/NY-Building-Electrification-Cost_Full-Report_6.22.2022.pdf#:~:text=For%20new%20construction%2C%20the%20total%20construction%20costs%20for,full%20range%20of%20appliances%2C%20labor%20and%20infrastructure%20necessities.
    return 0
def savings_from_gas_disconnect(row, already_electrified, SH_electrified_after_this, DHW_electrified_after_this):
    """
    For buildings that fully electrify their heating and hot water systems, 
    buildings will have additional energy savings because they will be able to disconnect their natural gas account for heating 
    Delivery charges are based on the first 3 therms per month. 
    
    """
    if (not already_electrified) and (SH_electrified_after_this and DHW_electrified_after_this):
        return (row['SteamConnectionFee ($)'] + row['NGasConnectionFee ($)']) * npf.npv(cnst.discount_rate, [1] * cnst.decision_horizon)
    return 0 

def pop_min_cost_row(existing_frame, cost_label='AdjustedCostPerTon'):
    """
    Helper frame: moves the first row of the existing frame to the new frame. 
    Used for determining the load order (building one piece at a time) 
    """
    index_to_move = np.argmin(existing_frame[cost_label])
    new_row = existing_frame.iloc[index_to_move:index_to_move+1, :]
    range_except_moved_item  = list(range(0,index_to_move)) + list(range(index_to_move + 1, len(existing_frame)))
    return existing_frame.iloc[range_except_moved_item, :], new_row

def distribute_J_51_reductions(annual_caps, cost_of_work, J_51_benefit_pct):
    if not (cost_of_work > 0):
        return np.zeros(20)
    annual_reduction = np.minimum(cost_of_work* 0.0833 * J_51_benefit_pct, annual_caps )
    total_reductions = np.zeros(20)
    max_remaining_abatement = J_51_benefit_pct * cost_of_work
    for j in range(20):
        if annual_reduction[j] >= max_remaining_abatement:
            total_reductions[j] = max_remaining_abatement 
            break
        if np.isnan(annual_reduction[j]):
            total_reductions[j] = 0
        else:
            total_reductions[j] = annual_reduction[j]
            max_remaining_abatement -= annual_reduction[j]
    return total_reductions

def calculate_J_51(_row, ongoing_J51_eligible, J_51_eligible_cap, J_51_benefit_pct, resunits, propertyClass, covered_items):
    if (_row['ECM'] not in covered_items) or \
        (('amily' in propertyClass) and ((_row['UpFrontCost'] + ongoing_J51_eligible) / resunits <= 1500)):
        # If amount spent per unit is less than 1500 or not in covered items list, not eligible for J51 (only for multifamily properties; others are hypothetical)
        _row['total_eligible_J_51_Incentive']  = 0
        _row['total_eligible_J_51_total_spent']  = 0
        return _row 
    total_reductions = distribute_J_51_reductions(annual_caps=J_51_eligible_cap, 
                                                  cost_of_work = _row['UpFrontCost'] + ongoing_J51_eligible, J_51_benefit_pct=J_51_benefit_pct)
    # Get to NPV: what is total cost? 
    _row['total_eligible_J_51_Incentive']  = npf.npv(cnst.discount_rate, total_reductions[:15])
    _row['total_eligible_J_51_total_spent']  = np.sum(total_reductions)
    return _row 

def calculate_IRA(ecm_frame, row, ongoing_spent, ongoing_energy_savings):
    CumulativeSavings = ecm_frame['EnergySavings'] + ongoing_energy_savings
    CumulativeSavings_pct = (CumulativeSavings / row['ASHRAE_average_cost_per_sqft'] / row['CalculaGFA']).round(2)
    PotentialIRABenefit = np.where(CumulativeSavings_pct >= 0.25, 0.02 * CumulativeSavings_pct, 0)
    PotentialIRABenefit = np.minimum(PotentialIRABenefit, 1 )
    IRA_reduction = np.minimum(ecm_frame['UpFrontCost'] + ongoing_spent, PotentialIRABenefit * row['CalculaGFA'])
    return IRA_reduction
def find_load_order(ecm_frame, row,  ecms_adopted, ConEd_limit, year, using_IRA, using_ICAP, using_J_51, using_Rebates, 
                    J_51_covered_items, J_51_benefit_pct,
                         ecm_SH_elec, ecm_DHW_elec,):
    """
    Determines the load order for retrofit measures. 
    Adjusts load order depending on availability of incentive programs. 
    """
    ecms_considered = ecm_frame['ECM'].unique()
    HCR_space_heating_benefit = ecm_frame.loc[ecm_frame.ECM == ecm_SH_elec, 'HCR_Incentive'].iloc[0] if ecm_SH_elec in ecms_considered else 0 
    all_incentives = cnst.incentive_sources + ['ICAP','IRA','J_51']
    J_51_eligible_cap = row[[f'J_51_eligible_{min(_year, 2050)}' for _year in range(year, year + 20)]].values / 2
    J_51_eligible_cap -= row[[f'J_51_spent_{_year}' for _year in range(year, year + 20)]].values
    # Note: J_51_eligible is half of the total tax liability per year
    new_frame = None
        
    ongoing_ICAP_claimed = 0 
    ongoing_J51_claimed = 0 
    ongoing_IRA_claimed =0
    ongoing_J51_total_outlay = 0
    total_spent = 0
    total_energy_savings = 0 
    total_J51_eligible_spent = 0

    if not using_J_51:
        ecm_frame['J_51_Incentive']  = 0
        ecm_frame['J_51_total_spent']  = 0
        ecm_frame['J_51_Total_Outlay'] = 0
    if not using_Rebates:
        # Note: not sure if this is the right place to do this. 
        for source in cnst.incentive_sources:
            ecm_frame[f'{source}_Incentive'] = 0 
    recalculate_IRA = using_IRA and ((row['numfloors'] >= 3) or ('family' not in str(row['PropertyClass']).lower()))
    if not recalculate_IRA:
        # Either scenario is not using IRA, or the row is not eligible for IRA incentive 
        ecm_frame['IRA_Incentive'] = 0
    while len(ecm_frame) > 0:
        unique_ECMs = ecm_frame['ECM'].unique()
        if using_J_51:
            _calculate_J_51 = lambda x: calculate_J_51(x, total_J51_eligible_spent, J_51_eligible_cap, J_51_benefit_pct, row['unitsres'], row['PropertyClass'], J_51_covered_items)
            ecm_frame = ecm_frame.apply(_calculate_J_51, axis=1)
            ecm_frame['J_51_Incentive'] = np.where(ecm_frame['total_eligible_J_51_Incentive'] > 0, ecm_frame['total_eligible_J_51_Incentive'] - ongoing_J51_claimed, 0 )
            ecm_frame['J_51_Total_Outlay'] = np.where(ecm_frame['total_eligible_J_51_total_spent'] > 0, ecm_frame['total_eligible_J_51_total_spent'] - ongoing_J51_total_outlay, 0 )
        if recalculate_IRA:
            # if eligible for IRA Benefits 
            # Do the calculation for IRA benefits here 
            Cumulative_IRA_Incentive = calculate_IRA(ecm_frame, row, total_spent, total_energy_savings)
            ecm_frame['IRA_Incentive']= Cumulative_IRA_Incentive - ongoing_IRA_claimed
        if using_ICAP and row.ICAP and (row.CURR_ABT == False):
            # Building is eligible to claim ICAP tax abatement 
            cumulative_ICAP_Incentive = np.where(total_spent + ecm_frame['UpFrontCost'] > row['MRE'], 
                                                np.minimum(total_spent + ecm_frame['UpFrontCost'], row['TOTABT_NOM_2024']),
                                                0)
            ecm_frame['ICAP_Incentive'] = cumulative_ICAP_Incentive - ongoing_ICAP_claimed
        else:
            ecm_frame['ICAP_Incentive'] = 0
        if using_Rebates:
            ecm_frame['ConEd_Incentive'] = np.minimum(ecm_frame['ConEd_Incentive'], ConEd_limit)
        #TODO: add multifamily requirement to even check for this rebate
        if using_Rebates and (ecm_SH_elec in ecms_considered) and (HCR_space_heating_benefit > 0) and \
            not (((row.Wall_R_Value >= 13) or ('CRC_Wall_Insulation' in ecms_adopted) ) and \
                  ((row.Roof_R_Value >= 30) or ('CRC_Roof_Insulation' in ecms_adopted) )):
            # Per HCR rules, only eligible for space heating benefit if building envelope meets NYCECC prescriptive measures
            # https://hcr.ny.gov/system/files/documents/2024/06/clean-energy-initiative-substantial-rehab-term-sheet-may-2024.pdf
            # Standards: wall insulation R-13, roof insulation R-30 https://dos.ny.gov/system/files/documents/2020/09/2020-ecccnys-november-2019.pdf 
            if ecm_SH_elec in unique_ECMs: 
                # Not eligible for benefit unless complete roof, wall retrofits
                ecm_frame.loc[ecm_frame.ECM == ecm_SH_elec, 'HCR_Incentive'] = 0
            if ('Electrified_CRC_Wall_Insulation' in unique_ECMs) and (('Electrified_CRC_Roof_Insulation' in ecms_adopted) or \
                                                           (('Electrified_CRC_Roof_Insulation' in ecms_considered) and ('Electrified_CRC_Roof_Insulation' not in unique_ECMs))):
                # If roof is already to code, property can claim heating benefit after installing wall insulation 
                ecm_frame.loc[ecm_frame.ECM == 'Electrified_CRC_Wall_Insulation', 'HCR_Incentive'] = HCR_space_heating_benefit
            if ('Electrified_CRC_Roof_Insulation' in unique_ECMs) and (('Electrified_CRC_Wall_Insulation' in ecms_adopted) or  \
                                                           (('Electrified_CRC_Wall_Insulation' in ecms_considered) and ('Electrified_CRC_Wall_Insulation' not in unique_ECMs))):
                # If wall insulation is already to code, property can claim heating benefit after installing roof insulation 
                ecm_frame.loc[ecm_frame.ECM == 'Electrified_CRC_Roof_Insulation', 'HCR_Incentive'] = HCR_space_heating_benefit
        # calculate each row-level field: ConEd_Incentive, ICAP_Incentive, J51_Incentive 
        # only if using each one; if not using, it's 0 
        # Once this is determined, get the adjusted_total_cost 
        # Then sort and move first row to new frame 
        ecm_frame['AdjustedCost'] = ecm_frame['UpFrontCost'] - ecm_frame['EnergySavingsNPV'] - ecm_frame[[f'{source}_Incentive' for source in all_incentives]].sum(axis=1)
        ecm_frame['AdjustedCostPerTon'] = ecm_frame['AdjustedCost'] / ecm_frame['Emissions_Reduction_NPV']
        ecm_frame['AdjustedCostPerTon'] = ecm_frame['AdjustedCostPerTon'].fillna(np.inf)
        # display(ecm_frame)
        if cnst.ELECTRIFICATION_READINESS in unique_ECMs:
            new_row = ecm_frame[ecm_frame.ECM == cnst.ELECTRIFICATION_READINESS]
            ecm_frame = ecm_frame[ecm_frame.ECM != cnst.ELECTRIFICATION_READINESS]
        elif ecm_SH_elec in unique_ECMs:
            # If considering SH electrification, consider before any other measures
            new_row = ecm_frame[ecm_frame.ECM == ecm_SH_elec]
            ecm_frame = ecm_frame[ecm_frame.ECM != ecm_SH_elec]
        elif ecm_DHW_elec in unique_ECMs:
            # If considering DHW electrification, consider before any other measures (except SH electrification)
            new_row = ecm_frame[ecm_frame.ECM == ecm_DHW_elec]
            ecm_frame = ecm_frame[ecm_frame.ECM != ecm_DHW_elec]
        else:
            ecm_frame, new_row = pop_min_cost_row(ecm_frame, cost_label='AdjustedCostPerTon')
        new_frame = pd.concat([new_frame, new_row])
        assert len(new_row) == 1, display(ecm_frame) 
        new_row = new_row.iloc[0,:]
        total_spent += new_row['UpFrontCost']
        total_energy_savings += new_row['EnergySavings']
        if new_row['ECM'] in J_51_covered_items:
            total_J51_eligible_spent += new_row['UpFrontCost']
        ongoing_ICAP_claimed += new_row['ICAP_Incentive']
        ongoing_J51_claimed += new_row['J_51_Incentive']
        ongoing_IRA_claimed += new_row['IRA_Incentive']
        ongoing_J51_total_outlay += new_row['J_51_Total_Outlay']
        if using_Rebates:
            ConEd_limit = ConEd_limit - new_row['ConEd_Incentive'] # reduce the ongoing available ConEd incentive by the amount claimed. 
            # Because ConEd is the minimum of ConEd_limit and this incentive, this will never go below 0. 
        # display(new_frame)
    return new_frame 


def generate_initial_frame(row, year, ecms_adopted, ecms_considered, 
                           ecm_SH_elec, ecm_DHW_elec,
                            exclude_tenant_energy_costs=True, electrification_shifts_heating_costs=True,
                            electricity_price_factor=1):
    price_factor_suffix = '' if electricity_price_factor == 1 else f'_{electricity_price_factor}xElec'
    emission_reduction = {f'EmissionsReduction_{_year}':[row[f'{ecm}_{_year}_EmissionsReduction (tCO2e)'] \
                                                            for ecm in ecms_considered] for _year in cnst.years_list}
    incentive_dict = {f'{source}_Incentive': [row[f'incentive_{str(ecm).replace("Electrified_","")}_{year}_{source}'] \
                                              if (f'incentive_{ecm}_{year}_{source}' in row) else 0 \
                                                            for ecm in ecms_considered] for source in cnst.incentive_sources}
    upfront_cost = [row['{}_UpFrontCost'.format(str(ecm).replace('Electrified_',''))] \
                    for ecm in ecms_considered]

    # Need to adjust energy savings from electrification - should be relative to other efficiency measures 
    # Emissions adjustments are calculated separately, in adjust_emissions_dict 
    # No need to adjust if measures are already electrified, because then savings have already been accounted for 
    sh_electrified_measures = [ecm for ecm in ecms_adopted if ecm in cnst.SH_electrified_measures ]
    dhw_electrified_measures = [ecm for ecm in ecms_adopted if ecm in cnst.DHW_electrified_measures ]

    if exclude_tenant_energy_costs and (row.condo_coop == 'rental'):
        # If excluding tenant energy costs, building owner's decision
        # only includes energy savings from common area lighting and 
        # heat/hot water (if paying those bills) 
        def get_energy_savings(row, ecm, year, NPV):
            NPV_string = 'NPV' if NPV else ''
            if ecm in ['Cadence_common_area_lighting']:
                # Landlord always pays for common-area lighting, and benefits from LED upgrades 
                return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}']
            elif row.tenant_pays_heat: 
                # No energy savings for the owner, because landlord already pays 
                return 0 
            elif electrification_shifts_heating_costs and (ecm_SH_elec in ecms_adopted) and (ecm in cnst.SH_electrified_measures):
                # No energy savings for owner, because electrification already occurred and costs shifted to tenant 
                return 0 
            elif electrification_shifts_heating_costs and (ecm_DHW_elec in ecms_adopted) and (ecm in cnst.DHW_electrified_measures):
                # No energy savings for owner, because electrification already occurred and costs shifted to tenant 
                return 0 
            elif ecm in (cnst.SH_electrified_measures + cnst.DHW_electrified_measures):
                # If owner pays gas, they internalize energy savings from these measures 
                return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}']
            elif ecm == ecm_SH_elec:
                if electrification_shifts_heating_costs:
                    # Owner realizes cost savings from shifting heat to tenant, less any savings from related existing efficiency measures 
                    return row[f'CostShift_Space Heating_{year}{NPV_string}{price_factor_suffix}']- \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}' for _ecm in sh_electrified_measures]].sum()
                else: 
                    # Owner internalizes all energy savings, and benefit after electrification from existing efficiency measures
                    return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}'] - \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in sh_electrified_measures]].sum() + \
                    row[[f'Electrified_{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in sh_electrified_measures]].sum()
            elif ecm == ecm_DHW_elec:
                # May need to do some additional tests here - separate the case where the measure length > 0 
                if electrification_shifts_heating_costs: 
                    # Owner realizes cost savings from shifting heat to tenant, less any savings from related existing efficiency measures 
                    return row[f'CostShift_Service Water Heating_{year}{NPV_string}{price_factor_suffix}'] - \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in dhw_electrified_measures]].sum()
                else: 
                    # Owner internalizes all energy savings, and benefit after electrification from existing efficiency measures
                    return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}'] - \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in dhw_electrified_measures]].sum() + \
                    row[[f'Electrified_{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in dhw_electrified_measures]].sum()
            else:
                # Other measures are electricity savings; owner does not internalize any energy savings 
                return 0
    else: 
        def get_energy_savings(row, ecm, year, NPV):
            NPV_string = 'NPV' if NPV else ''
            if (ecm == ecm_SH_elec) and (len(sh_electrified_measures) > 0 ):
                return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}'] - \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in sh_electrified_measures]].sum() + \
                    row[[f'Electrified_{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in sh_electrified_measures]].sum()
            elif (ecm == ecm_DHW_elec) and (len(dhw_electrified_measures) > 0 ):
                return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}'] - \
                    row[[f'{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in dhw_electrified_measures]].sum() + \
                    row[[f'Electrified_{_ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}' for _ecm in dhw_electrified_measures]].sum()
            else:
                return row[f'{ecm}_{year}_EnergySavings{NPV_string}{price_factor_suffix}']
    energy_savings = [get_energy_savings(row, ecm, year, False)  for ecm in ecms_considered]
    energy_savings_NPV = [get_energy_savings(row, ecm, year, True)  for ecm in ecms_considered]
    emissions_reduction_NPV = [row[f'{ecm}_{year}_EmissionsReductionNPV'] for ecm in ecms_considered]
    entry_dict = {f'ECM':ecms_considered, 'Emissions_Reduction_NPV':emissions_reduction_NPV,  
                    'UpFrontCost':upfront_cost,
                    'EnergySavings':energy_savings, 'EnergySavingsNPV':energy_savings_NPV}
    entry_dict.update(emission_reduction)
    entry_dict.update(incentive_dict)
    ecm_frame = pd.DataFrame(entry_dict)
    return ecm_frame


def adjust_penalties_for_beneficial_electrification(ecm_frame, row, year, emissions_dict, GFE, SH_elec, DHW_elec, ecm_SH_elec, ecm_DHW_elec):

    ecm_frame['BeneficialElectrification_2024'] = 0
    ecm_frame['BeneficialElectrification_2030'] = 0
    if (year == 2024) and (SH_elec or DHW_elec):
        beneficial_electrifiation_per_kwh = 0.0013 # from https://www.nyc.gov/assets/buildings/pdf/LL88_LL97.pdf 
        # Assumes all beneficial electrification qualifying work will be completed before January 1, 2027, to be eligible for the 0.0013 credit 
        beneficial_electrification_per_kbtu = beneficial_electrifiation_per_kwh / cnst.kBtu_per_kWh # conversion factor from kwh to kbtu
        # Beneficial electrification calculation:
        # Calculate the potential beneficial electrification credit 
        eligible_heating = 0
        if SH_elec:
            eligible_heating -= row[f'{ecm_SH_elec}_electrified_heating']
        if DHW_elec:
            eligible_heating -= row[f'{ecm_DHW_elec}_electrified_heating']
        beneficial_electrification = beneficial_electrification_per_kbtu * eligible_heating
        # First attempt to apply beneficial electrification factor in 2024.
        emissions_gap_2024 = np.maximum(0, emissions_dict[2024] - ecm_frame[f'CumulativeReductions_2024'] - row[f'Emissions_limit_2024'])
        ecm_frame['BeneficialElectrification_2024'] = np.minimum(beneficial_electrification, emissions_gap_2024)
        # If under emissions limit, push excess to 2030-2034 period
        emissions_gap_2030 = np.maximum(0, emissions_dict[2030] - ecm_frame[f'CumulativeReductions_2030'] - row[f'Emissions_limit_2030'])
        # When calculating for 2030 period: accrued in 6 years, applied in 5 years (if applied 2030-2034). Hence 6/5 factor
        # If GFE, assume that electrification occurs in 2026 instead (buildings have 2 year delay). Factor is instead 4/5. 
        ecm_frame['BeneficialElectrification_2030'] = np.minimum(np.maximum((beneficial_electrification - emissions_gap_2024) * (4/5 if GFE else 6/5),0), emissions_gap_2030)
        ecm_frame.loc[ecm_frame.ECM == cnst.ELECTRIFICATION_READINESS, 'BeneficialElectrification_2024'] = 0 # Set credit of 0 for Electrification_Readiness
        ecm_frame.loc[ecm_frame.ECM == cnst.ELECTRIFICATION_READINESS, 'BeneficialElectrification_2030'] = 0 # Set credit of 0 for Electrification_Readiness
        # ecm_frame['BeneficialElectrification_2030'][ecm_frame.ECM == cnst.ELECTRIFICATION_READINESS] = 0 # Set credit of 0 for Electrification_Readiness
        ecm_frame[f'Penalty_2024'] = ecm_frame[f'Penalty_2024'] - ecm_frame['BeneficialElectrification_2024'] * cnst.fee_per_tco2e
        ecm_frame['Penalty_2030'] = ecm_frame['Penalty_2030'] - ecm_frame['BeneficialElectrification_2030'] * cnst.fee_per_tco2e
    return ecm_frame

def get_penalty_NPV(row, year, delay=0, use_RECs = False ):                                         
    """
    Calculates penalty, less REC credit.
    Penalty is only available between 2026 and 2030
    Based on analysis here: https://www.nyc.gov/assets/sustainablebuildings/downloads/pdfs/LL97_RECs_Policy.pdf
    """
    penalties = [0] * delay
    year_coeff = 2024
    for _year in range(year + delay, year + 15):
        if _year in cnst.years_list:
            year_coeff = _year
        penalty = row[f'Penalty_{year_coeff}']
        if use_RECs and (_year in range(2026, 2031)):
            penalty = np.maximum(0, penalty + (cnst.REC_cost_per_tco2e - cnst.fee_per_tco2e )* row['REC_eligible'] )   # Adjust penalty so that properties pay REC_credit price instead of fee_per_tco2e for all REC_eligible emissions
        penalties.append(penalty)
    return npf.npv(cnst.discount_rate,penalties)

def find_least_cost_ECMs(row, year, ecms_adopted, ecms_considered, emissions_dict, SH_elec, DHW_elec, 
                         ecm_SH_elec, ecm_DHW_elec,
                         include_ICAP = False, include_J_51 = False, include_Rebates = False,
                         J_51_benefit_pct=0, 
                        include_IRA = False, GFE=False, 
                        remaining_ConEd = np.inf, J_51_covered_items = [],
                         verbose=False, force_compliance=False,
                         exclude_tenant_energy_costs=True, electrification_shifts_heating_costs=True,
                           electricity_price_factor=1  ):
    """
    For a building, for a particular year, finds the lowest cost option to either do work or pay penalties.
    Assumes building owner has a 15-year time horizon. 
    Arguments:
    row: the property-level record this function operates on 
    year: the year of calculation. Used to find emissions limits and emissions factors. 
    ecms_considered: the list of retrofits under consideration. These should be filtered to include only suitable ECMs that have not already been implemented 
    emissions_dict: this dictionary holds the emissions from the property in each year, without any reductions from current ECMs but with reductions from ECMs in other time periods 
    SH_elec: whether the set of ECMs includes space heating electrification
    DHW_elec: whether the set of ECMs includes DHW electrification
    ecm_SH_elec: the name of the spaceheating electrification ECM 
    ecm_DHW_elec: the name of the DHW electrification ECM 
    include_ICAP: whether to calculate ICAP benefits 
    include_J_51: whether to calculate J-51 (or J-51-style) tax abatement 
    include_Rebates: whether to apply rebates from ConEd, NYSERDA, and HPD 
    J_51_benefit_pct: the percentage of project costs abated by J-51
    include_IRA: whether to calculate IRA benefits 
    GFE: whether the property is using good faith efforts 
    remaining_ConEd: the total remaining amount of ConEd funds available. 
    J_51_covered_items: the list of retrofits eligible for the J-51 tax abatement. 
    """
    ecm_frame = generate_initial_frame(row, year, ecms_adopted, ecms_considered, 
                                       ecm_SH_elec, ecm_DHW_elec, 
                                       exclude_tenant_energy_costs=exclude_tenant_energy_costs, electrification_shifts_heating_costs=electrification_shifts_heating_costs,
                                       electricity_price_factor=electricity_price_factor)
    ecm_frame = find_load_order(ecm_frame, row, ecms_adopted, ConEd_limit=remaining_ConEd, year=year,
                                 using_ICAP=include_ICAP, using_J_51=include_J_51,using_IRA=include_IRA, using_Rebates=include_Rebates,
                                  ecm_SH_elec=ecm_SH_elec, ecm_DHW_elec=ecm_DHW_elec, 
                                  J_51_covered_items=J_51_covered_items, J_51_benefit_pct=J_51_benefit_pct )
    if (year == 2024) and not GFE:
        # Need to add elec_reduction before adding additional first_row
        base_elec = row['Elec_kBtu']
        ecm_frame['elec_reduction']= [row[f'{ecm}_Electricity_Reduction_kBtu'] for ecm in ecms_considered]
    # display(ecm_frame)
    # Add additional row: no ECM option if not considering electrification 
    considering_electrification = (ecm_SH_elec in ecms_considered) or (ecm_DHW_elec in ecms_considered)
    if not considering_electrification:
        first_row = pd.DataFrame({x:[0] for x in list(ecm_frame)})
        ecm_frame = pd.concat([first_row, ecm_frame])
    # Calculate cumulative reductions and penalty, in each calculation period
    ecm_frame['CumulativeCost'] = ecm_frame['AdjustedCost'].cumsum()
    # display(ecm_frame)

    for _year in cnst.years_list:
        ecm_frame[f'CumulativeReductions_{_year}'] = ecm_frame[f'EmissionsReduction_{_year}'].cumsum()
        # Amount over cap: emissions - reductions - emissions_cap
        ecm_frame[f'Penalty_{_year}'] = cnst.fee_per_tco2e * np.maximum(0, emissions_dict[_year] - ecm_frame[f'CumulativeReductions_{_year}'] - row[f'Emissions_limit_{_year}'])
    if (year == 2024) and GFE and (not (SH_elec or DHW_elec)):
        # Good faith effort requires either electrification, or plan to meet both 2024 emissions and 2030 emissions. 
        # If not electrifying SH or DHW, need to meet 2024 and 2030 emissions caps. 
        for _year in [2024, 2030]:
            ecm_frame[f'Penalty_{_year}'] = np.where(ecm_frame[f'Penalty_{_year}'] > 0, np.inf, ecm_frame[f'Penalty_{_year}'])
    if (year <= 2030) and force_compliance:
        for _year in [2024, 2030]:
            ecm_frame[f'Penalty_{_year}'] = np.where(ecm_frame[f'Penalty_{_year}'] > 0, np.inf, ecm_frame[f'Penalty_{_year}'])

    if (year == 2024) and not GFE:
        ecm_frame['REC_eligible'] = (base_elec - ecm_frame['elec_reduction'].cumsum()) * cnst.emissions_by_fuel_year[year]['Electricity'] 
            # This property is eligible for the RECs purchase. Assuming properties will do so, this adjusts penalty calculation in the next phase 
    
    ecm_frame = adjust_penalties_for_beneficial_electrification(ecm_frame, row, year, emissions_dict, GFE,SH_elec, DHW_elec, ecm_SH_elec, ecm_DHW_elec)
    
    # Calculate NPV of penalty: apply after each row, using helper function above 
    # If delayed compliance (because 2-year delayed property, or because doing Good Faith Effort), this penalty changes 
    if (year == 2024) and ((row.pathway == 1) or GFE):
        calculate_penalty_NPV = lambda x: get_penalty_NPV(x, year, delay=2)
    elif (year == 2024) and (not GFE): 
        calculate_penalty_NPV = lambda x: get_penalty_NPV(x, year, use_RECs=True)
    else:
        calculate_penalty_NPV = lambda x: get_penalty_NPV(x, year)
    ecm_frame['Penalty_NPV'] = ecm_frame.apply(calculate_penalty_NPV, axis=1)
    # Cumulative cost: cost plus penalty 
    ecm_frame['CumulativeCost_after_Penalty'] = ecm_frame['CumulativeCost'] + ecm_frame['Penalty_NPV']
    # Least-cost option will be the frame with the lowest cost. 
    # Note that this may be the option with 0 actions
    assert not all(np.isnan(ecm_frame['CumulativeCost_after_Penalty'])), display(ecm_frame, row['BBL'])
    if verbose: display(ecm_frame)
    least_cost_index = ecm_frame['CumulativeCost_after_Penalty'].argmin()
    least_cost = ecm_frame['CumulativeCost_after_Penalty'].iloc[least_cost_index]
    to_return_frame = ecm_frame.iloc[:least_cost_index + 1,:]
    if not considering_electrification:
        # If not considering electrification, first row of the list is a dummy row with no additional information. 
        to_return_frame= to_return_frame.iloc[1:,:]
    return least_cost, to_return_frame


def calculate_energy_reductions(row, year, ecms_adopted, label_stem='EnergyReduction_'):
    for fuel_type in cnst.fuel_types:
        row[f'{label_stem}{fuel_type}_{year} (kBtu)'] = np.sum([row[f'{ecm}_{fuel_type}_Reduction_kBtu_{year}'] for ecm in ecms_adopted])


def make_decisions(row, include_ICAP, include_IRA, include_J_51, J_51_benefit_pct, 
                          J_51_covered_items, 
                          ConEd_Remaining_dict={}, include_Rebates=True, extend_incentives=True,
                          exclude_tenant_energy_costs=True, electrification_shifts_heating_costs=True,
                          J51_prohibits_cost_shift=True,
                          electricity_price_factor=1,
                          years_list = cnst.years_list,
                          force_compliance=False):
    propertyclass = 'MF' if 'amily' in row.PropertyClass else 'Comm' # For ConEd incentive dictionarly lookup 
    if row.pathway >= 4: 
        for year in cnst.years_list:
            row[f'ECMs_Installed_{year}'] = []
            row[f'ECMs_Installed_by_{year}'] = []
        row['All_ECMs'] = []
        return row # Do not calculate reductions for NYCHA, DCAS properties. 
    # First, find all eligible ECMs and whether building is electrified already 
    suitable_ecms, ecm_SH_elec, ecm_DHW_elec = get_suitable_ecms(row)
    SH_electrified, DHW_electrified = get_initial_electrification(row)
    # Buildings that only burn #4 Fuel Oil will need to pay $40,000 to replace their burner with an equivalent #2 Fuel Oil burner. 
    only_FO4 = (row['Oil4_kBtu'] > 0 ) & (row['Oil2_kBtu'] == 0)
    # Some buildings may already be electrified - if row fuel oil, ng, and steam are all 0
    ecms_adopted = []

    if row.pathway == 3: 
        if row.Adjusted_Emissions_exceedance_2030:
            ecms_adopted = ['PECM']
        for year in years_list:
            calculate_energy_reductions(row, year, ecms_adopted)
            row[f'ECMs_Installed_{year}'] = []
            row[f'ECMs_Installed_by_{year}'] = []
        row['All_ECMs'] = ecms_adopted
        return row 
    
    for year in years_list:
        _include_Rebates = include_Rebates and (extend_incentives or (year <= 2030)) # If not extending incentives, must use rebates before 2030 
        row[f'ECMs_Installed_{year}'] = []
        # Adjust emissions with previous ECMs, to keep track of progress already made 
        consider_SH_electrified, consider_DHW_electrified, adjusted_emissions_dict = get_adjusted_emissions_dict(row, year, SH_electrified, DHW_electrified, ecms_adopted)
        # Behavioral assumption: building owners have inertia and only implement changes when over cap
        if (adjusted_emissions_dict[SH_electrified, DHW_electrified][year] <= row[f'Emissions_limit_{year}']) or \
            ((row.pathway == 2) & (year < 2035)):
            if year == 2024: # No data on whether building energy systems qualify for beneficial electrification. 
                row['BeneficialElectrification_2024'] = 0
                row['BeneficialElectrification_2030'] = 0
            calculate_energy_reductions(row, year, ecms_adopted)
            row[f'ECMs_Installed_{year}'] = []
            row[f'ECMs_Installed_by_{year}'] = ecms_adopted.copy()
            only_FO4=False
            continue
#         Determine which scenarios to consider: DHW and SH electrification are treated separately 
        least_cost = np.inf 
        least_cost_frame = None
        least_cost_GFE = False 

        # ICAP accounting: if previous abatement is past term, property is eligible for new abatement
        if row['CURR_ABT'] and ((row['ICAP_TERM'] + row['most_recent_ICAP']) >= year):
            row['CURR_ABT'] = False 

        for _SH_electrified in consider_SH_electrified:
            for _DHW_electrified in consider_DHW_electrified:
                # Find list of ECMs, and the adjusted emissions dictionary (if DHW and SH are electrified)
                _adjusted_emissions = adjusted_emissions_dict[_SH_electrified,_DHW_electrified]
                ecms_considered = adjust_ecms_considered(row, suitable_ecms, ecms_adopted, _SH_electrified, _DHW_electrified, SH_electrified,
                                                          DHW_electrified, ecm_SH_elec=ecm_SH_elec, ecm_DHW_elec=ecm_DHW_elec,)
                if len(ecms_considered) == 0: continue # Don't consider doing work if there are no additional measures 
                # Find the least cost ECMs in this year, given the current SH and DHW electrification status. 
#                 If 2024, consider the two other options here: buildings can buy RECs xor get beneficial electrification. 
                GFE_set = [True, False] if (year == 2024) and (row.pathway == 0) else [False] 
                if include_J_51:
                    if J51_prohibits_cost_shift and electrification_shifts_heating_costs and exclude_tenant_energy_costs:
                        # Need to consider whether to claim J51 with the provision that owner can't shift heating costs to tenant 
                        J51_set = [True, False]
                    else:
                        J51_set = [True]
                else:
                    J51_set = [False]
                for J51 in J51_set:
                    for GFE in GFE_set: 
                        _electrification_shifts_heating_costs = False if (J51_prohibits_cost_shift and J51) else electrification_shifts_heating_costs
                        cost, ecm_frame = find_least_cost_ECMs(row, year, ecms_adopted, ecms_considered, _adjusted_emissions, 
                                                    _SH_electrified and not SH_electrified, 
                                                    _DHW_electrified and not DHW_electrified, 
                                                    ecm_SH_elec=ecm_SH_elec, ecm_DHW_elec=ecm_DHW_elec,
                                                    GFE=GFE, 
                                                    include_IRA = include_IRA, include_ICAP=include_ICAP, 
                                                    include_J_51=J51,J_51_benefit_pct=J_51_benefit_pct, J_51_covered_items=J_51_covered_items, 
                                                    include_Rebates=_include_Rebates, remaining_ConEd = ConEd_Remaining_dict[propertyclass,year],
                                                    force_compliance=force_compliance,
                                                    exclude_tenant_energy_costs=exclude_tenant_energy_costs, 
                                                    electrification_shifts_heating_costs=_electrification_shifts_heating_costs,
                                                    electricity_price_factor=electricity_price_factor
                                                    )
                        # If electrifying both heating and water, apply NPV of savings from disconnecting gas service. 
                        cost -= savings_from_gas_disconnect(row, already_electrified = SH_electrified and DHW_electrified, 
                                                            SH_electrified_after_this = (ecm_SH_elec in ecm_frame.ECM.unique()) or SH_electrified,
                                                            DHW_electrified_after_this =(ecm_DHW_elec in ecm_frame.ECM.unique()) or DHW_electrified)
                        # print(_SH_electrified,_DHW_electrified,GFE,cost)
                        if GFE and (not _SH_electrified) and (not _DHW_electrified): 
                            # If not using GFE for electrification readiness, GFE will involve pursuing ASHRAE level 1 audit 
                            cost += 0.03 * row['CalculaGFA']  # Cost estimate from OMB - $0.03/sqft for an AHSRAE level 1 audit
                        if only_FO4 and (not _SH_electrified) and (not _DHW_electrified):
                            cost += 40000 # Cost of converting boiler to comply with fuel oil ban, per Cadence 
                            # Assume buildings only pay if not already burning #2 FO, and that all buildings comply with FO ban
                        if cost < least_cost:
                            least_cost = cost 
                            least_cost_frame = ecm_frame.copy()
                            least_cost_GFE = GFE 
#         Now we've found the least-cost option - first unpack, then process stored results. 
        if least_cost >= np.inf: 
            """
            No feasible option - return an empty set of adopted measures. 
            """
            row[f'ECMs_Installed_{year}'] = []
            row[f'ECMs_Installed_by_{year}'] = ecms_adopted.copy()
            row['BeneficialElectrification_2024'] = 0
            row['BeneficialElectrification_2030'] = 0
            continue
        
        only_FO4 = False # Assuming all buildings comply with FO4 ban after first period 

        least_cost_ecms = list(least_cost_frame['ECM'])
        for incentive_source in ['IRA','ICAP','J_51'] + cnst.incentive_sources:
            row[f'incentive_{year}_{incentive_source}'] = float(least_cost_frame[f'{incentive_source}_Incentive'].sum())
        row[f'total_outlay_{year}_J_51'] = float(least_cost_frame[f'J_51_Total_Outlay'].sum())

        if row[f'incentive_{year}_ICAP'] > 0:
            row['CURR_ABT'] = True
            row['most_recent_ICAP'] = year
        if row[f'incentive_{year}_J_51'] > 0:
            row['J_51_used'] = year
            J_51_eligible_cap = row[[f'J_51_eligible_{min(_year, 2050)}' for _year in range(year, year + 20)]].values / 2
            J_51_eligible_cap -= row[[f'J_51_spent_{_year}' for _year in range(year, year + 20)]].values
            assert np.sum(J_51_eligible_cap) < np.inf, (J_51_eligible_cap, row.BBL, row[f'incentive_{year}_J_51'])
            assert row[f'incentive_{year}_J_51'] < np.inf, (J_51_eligible_cap, row.BBL, row[f'incentive_{year}_J_51'])
            J_51_benefits = distribute_J_51_reductions(annual_caps=J_51_eligible_cap, 
                                                       cost_of_work=row[f'total_outlay_{year}_J_51'], J_51_benefit_pct=1) # Here, the J-51 cost is already computed; do not replace 
            for i, _year in enumerate(range(year, year + 20)):
                row[f'J_51_spent_{_year}'] += J_51_benefits[i]
            # distribute the amount of j51 claimed among years when it can be claimed 
        if ecm_SH_elec in least_cost_ecms:
            SH_electrified = True 
            row['YearSpaceHeatElectrified'] = year
        if ecm_DHW_elec in least_cost_ecms:
            DHW_electrified = True 
            row['YearDHWElectrified'] = year
        if _include_Rebates:
            ConEd_Remaining_dict[propertyclass, year] -= row[f'incentive_{year}_ConEd']
        if len(least_cost_frame) == 0:
            row['BeneficialElectrification_2024'] = 0
            row['BeneficialElectrification_2030'] = 0
        else:
            row['BeneficialElectrification_2024'] = least_cost_frame['BeneficialElectrification_2024'].iloc[-1]
            row['BeneficialElectrification_2030'] = least_cost_frame['BeneficialElectrification_2030'].iloc[-1]
        for ecm in least_cost_ecms:
            row[f'{ecm}_Adopted'] = year

        if year == 2024:
            row['GoodFaithEfforts'] = least_cost_GFE
        row[f'Total_Installed_Cost_{year}'] = row[['{}_UpFrontCost'.format(str(ecm).replace('Electrified_','')) \
                    for ecm in least_cost_ecms]].sum()
        row[f'ECMs_Installed_{year}'] = least_cost_ecms
        ecms_adopted += least_cost_ecms 
        ecms_adopted = adjust_ecms_if_electrified(ecms_adopted, SH_electrified, DHW_electrified)
        row[f'ECMs_Installed_by_{year}'] = ecms_adopted.copy()
        calculate_energy_reductions(row, year, ecms_adopted)

        
    row['All_ECMs'] = ecms_adopted.copy()
    return row 

def process_output(df, outfile=None, years_list = cnst.years_list):
    output_fields = ['BBL','Borough_Code','Borough','CensusTract_GEOID','pathway','Program','CalculaGFA','PMPropType','PropertyClass','YearBuilt','av_per_du','unitsres','condo_coop']
    for fuel_type in cnst.fuel_types:
        output_fields += cf.get_matching_labels(df, f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}')
        output_fields += cf.get_matching_labels(df, f'EnergyReduction_{fuel_type}')
        output_fields += [cnst.fuel_type_crosswalk[fuel_type]]
    output_fields += cf.get_matching_labels(df, 'BeneficialElectrification')
    output_fields += cf.get_matching_labels(df, f'Emissions_')
    output_fields += cf.get_matching_labels(df, f'EmissionsReduction (tCO2e)')
    output_fields += cf.get_matching_labels(df, f'_Adopted')
    output_fields += cf.get_matching_labels(df, f'_EnergySavings')
    output_fields += cf.get_matching_labels(df, f'J_51_spent_')
    output_fields += ['Oil2_kBtu','Oil4_kBtu']
    if 2024 in years_list: output_fields += ['GoodFaithEfforts',]
    output_fields += ['All_ECMs','YearSpaceHeatElectrified','YearDHWElectrified']
    for year in years_list:
        df[f'total_emissions_{year}'] = np.array([(df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}_{year}'] -
                                                    df[f'EnergyReduction_{fuel_type}_{year} (kBtu)']) * 
                                                    cnst.emissions_by_fuel_year[year][fuel_type] for fuel_type in cnst.fuel_types]).sum(axis=0)
        df[f'total_reductions_{year}'] = np.array([(df[f'EnergyReduction_{fuel_type}_{year} (kBtu)']) * 
                                                    cnst.emissions_by_fuel_year[year][fuel_type] for fuel_type in cnst.fuel_types]).sum(axis=0)
        output_fields += [f'total_emissions_{year}',f'total_reductions_{year}']
        for incentive_source in ['J_51','Hypothetical','ICAP','IRA'] + cnst.incentive_sources:
            incentive_label = f'incentive_{year}_{incentive_source}'
            if incentive_label not in df:
                df[incentive_label] = 0
            output_fields += [incentive_label]
        df[f'incentive_{year}_total'] = df[[f'incentive_{year}_{incentive_source}' for incentive_source in['J_51','Hypothetical','ICAP','IRA'] + cnst.incentive_sources]].sum(axis=1)
        output_fields += [f'incentive_{year}_total',f'total_outlay_{year}_J_51',f'Total_Installed_Cost_{year}',f'ECMs_Installed_{year}',f'ECMs_Installed_by_{year}',] 
    if outfile: 
        df[output_fields].to_csv(outfile, index=False)