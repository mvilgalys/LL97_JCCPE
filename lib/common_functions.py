import pandas as pd
import numpy as np
import sys 
import os
sys.path.append(os.path.relpath("../lib/"))
import constants as cnst
import requests
import numpy_financial as npf
from sklearn.impute import KNNImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

def string2num(df,column):
  df[column] = [str(n).replace(',','').replace('-','').replace('$','') for n in df[column]]
  df[column] = pd.to_numeric(df[column], errors='coerce').fillna(0)
  return df[column]
def get_matching_labels(df, label, label2=None):
    if label2:
        [x for x in list(df) if (label.lower() in x.lower()) and (label2.lower() in x.lower())]
    return [x for x in list(df) if label.lower() in x.lower()]

def borough_block_lot_to_BBL(boro, block, lot):
    return boro*1e9 + block*1e4 + lot 

def borough_lookup(borough_code):
    match borough_code:
        case 1:
            return 'MANHATTAN'
        case 2:
            return 'BRONX'
        case 3:
            return 'BROOKLYN'
        case 4:
            return 'QUEENS'
        case 5:
            return 'STATEN ISLAND'
        case _:
            return np.nan 
proxies = {
   'http': 'http://10.224.0.153:8080',
   'https': 'http://10.224.0.153:8080',
    'ftp':'http://10.224.0.153:8080'
}

def my_write(url, outfile):
    if os.path.exists(outfile):
        return 
    else:
        cwd = os.getcwd()
        if ('VilgalysM' in cwd):
            r = requests.get(url,proxies=proxies)
        else:
            r = requests.get(url)
        open(outfile, 'wb').write(r.content)


def get_NPV_reduction(df, labels):
    discount_frame = np.array([(1 - cnst.discount_rate)**x  for x in range(len(labels))])
    return df[labels] @ discount_frame 

def calculate_emissions_reduction_NPV(df, ecm, year, num_years=cnst.decision_horizon):
    years_for_calculation = get_years_for_NPV_calculation(year, num_years=num_years)
    labels = [f'{ecm}_{_year}_EmissionsReduction (tCO2e)' for _year in years_for_calculation]
    emissions_reduction_NPV = get_NPV_reduction(df, labels)
    return emissions_reduction_NPV

def calculate_cost_savings(df, ecm_no, year=None, num_years=cnst.decision_horizon, elec_factor=1):
#     Calculates the cost savings from the given ECM, for the given year. 
# Cost savings differ over time because baseline efficiency increases, reducing energy savings.         
    to_return = np.zeros(len(df))
    for fuel_type in cnst.fuel_types:
        if year is None: 
            NPV_adjustment = npf.npv(cnst.discount_rate, np.ones(num_years))
            NPV_reduction = NPV_adjustment * df[f'{ecm_no}_{fuel_type}_Reduction_kBtu'] * df[f'{cnst.cost_label_crosswalk[fuel_type]}Rate ($/kBtu)']
        else:
            years_for_calculation = get_years_for_NPV_calculation(year, num_years=num_years)
            labels = [f'{ecm_no}_{fuel_type}_Reduction_kBtu_{_year}' for _year in years_for_calculation]
            energy_reduction_NPV = get_NPV_reduction(df, labels)
            NPV_reduction = energy_reduction_NPV * df[f'{cnst.cost_label_crosswalk[fuel_type]}Rate ($/kBtu)']
        if fuel_type == 'Electricity':
            NPV_reduction = NPV_reduction * elec_factor
        to_return += NPV_reduction
    return to_return 


def get_dominant_heating_fuel(df):
    dominant_fuel = np.where((df['share_of_Space Heating_from_Natural Gas'] >= df['share_of_Space Heating_from_Steam'])\
                              & (df['share_of_Space Heating_from_Natural Gas'] >= df['share_of_Space Heating_from_Fuel Oil'])\
                              & (df['share_of_Space Heating_from_Natural Gas'] >= df['share_of_Space Heating_from_Electricity']), 'Natural Gas', np.where(
                             (df['share_of_Space Heating_from_Electricity'] >= df['share_of_Space Heating_from_Steam'])\
                              & (df['share_of_Space Heating_from_Electricity'] >= df['share_of_Space Heating_from_Fuel Oil'])\
                              & (df['share_of_Space Heating_from_Electricity'] >= df['share_of_Space Heating_from_Natural Gas']), "Electricity", np.where(
                             (df['share_of_Space Heating_from_Steam'] >= df['share_of_Space Heating_from_Electricity'])\
                              & (df['share_of_Space Heating_from_Steam'] >= df['share_of_Space Heating_from_Fuel Oil'])\
                              & (df['share_of_Space Heating_from_Steam'] >= df['share_of_Space Heating_from_Natural Gas']), "Steam", np.where(
                              (df['share_of_Space Heating_from_Fuel Oil'] >= df['share_of_Space Heating_from_Steam'])\
                              & (df['share_of_Space Heating_from_Fuel Oil'] >= df['share_of_Space Heating_from_Electricity'])\
                              & (df['share_of_Space Heating_from_Fuel Oil'] >= df['share_of_Space Heating_from_Natural Gas']), "Fuel Oil", "None"
                             ))))
    return dominant_fuel

def get_matches_at_depth(depth, df, df_with_feature, categorical_features):
    df_with_feature['stratified_category_label'] = df_with_feature[categorical_features[:depth]].apply(lambda x: '_'.join([str(_x) for _x in x]), axis=1)
    df['stratified_category_label'] = df[categorical_features[:depth]].apply(lambda x: '_'.join([str(_x) for _x in x]), axis=1)
    counts = df_with_feature['stratified_category_label'].value_counts()
    return df['stratified_category_label'].apply(lambda x: counts[x] if x in counts else 0)

def stratified_KNN_imputation(df, target_labels, continuous_features, categorical_targets = [],
                    categorical_features =  ['AnyNG','AnyFO','AnySteam','PropertyClass','Borough','Decade_built','condo_coop'], min_category_size = 30):
    """
    Uses KNN imputation with continuous features, after stratifying the dataset using categorical features. 
    Order of categorical features is important for stratification: stratification attempts to split along 
    each feature succesively, and halts when the subsite is below min_category_size. 
    """
    df_with_feature = df.dropna(subset=target_labels, how='any')
    num_features = len(categorical_features)
    for match_depth in range(num_features):
        df[f'matches_depth_{match_depth}'] = get_matches_at_depth(match_depth, df, df_with_feature, categorical_features)
    df['maximum_depth'] = df.apply(lambda row: \
                                num_features - 1 if row[f'matches_depth_{num_features - 1}'] >= min_category_size \
                                    else min([i for i in range(num_features) if row[f'matches_depth_{i}'] < min_category_size]) - 1, 
                                axis=1)
    new_df = None 
    for depth in df.maximum_depth.unique():
        df['stratified_category_label'] = df[categorical_features[:depth]].apply(lambda x: '_'.join([str(_x) for _x in x]), axis=1)
        df_at_depth = df[df.maximum_depth == depth].copy()
        for label in df_at_depth['stratified_category_label'].unique():
            subset = df_at_depth[df_at_depth.stratified_category_label == label].copy()
            imputer = KNNImputer(n_neighbors=5, weights='distance')
            scaler = StandardScaler()
            _continuous_features = [feature for feature in continuous_features if subset[feature].dropna().shape[0] >= min_category_size]
            if len(_continuous_features) > 0:
                subset[_continuous_features] = scaler.fit_transform(subset[_continuous_features]) # standardize each continuous predictor 
            x_labels = _continuous_features + target_labels
            imputer.fit(df[df.stratified_category_label == label][x_labels])
            values = imputer.transform(subset[x_labels])
            values = pd.DataFrame(data=values, columns=x_labels)
            values['BBL'] = subset['BBL'].values
            new_df = pd.concat([new_df, values], ignore_index=True )
    if len(categorical_targets) > 0:
        new_df[categorical_targets] = np.random.binomial(1, new_df[categorical_targets])
    return new_df[['BBL'] + target_labels]

def impute_fuel_shares_with_rf(df, target_labels, continuous_features, categorical_features, fill_only_na=True, test_size=0.2, random_state=42):
    reports = {}
    feature_importances = {}

    # One-hot encode categorical features 
    

def impute_suitability_with_rf(df, suitability_fields, predictor_cols, training_df=None, fill_only_na=True, test_size=0.2, random_state=42):

    reports = {}
    feature_importances = {}

    # One-hot encode
    df_encoded = pd.get_dummies(df[predictor_cols], drop_first=True)
    train_encoded = pd.get_dummies(training_df[predictor_cols], drop_first=True)

    # Align columns (important!)
    train_encoded, df_encoded = train_encoded.align(df_encoded, join='left', axis=1, fill_value=0)

    for target_col in suitability_fields:
        known = training_df.dropna(subset=[target_col])
        X_train = train_encoded.loc[known.index]
        y_train = known[target_col].astype(int)

        model = RandomForestClassifier(n_estimators=100, random_state=random_state)
        model.fit(X_train, y_train)

        # validation
        X_tr, X_val, y_tr, y_val = train_test_split(X_train, y_train, test_size=test_size, random_state=random_state)
        val_model = RandomForestClassifier(n_estimators=100, random_state=random_state)
        val_model.fit(X_tr, y_tr)
        y_pred = val_model.predict(X_val)
        reports[target_col] = classification_report(y_val, y_pred, output_dict=True)
        feature_importances[target_col] = dict(zip(X_tr.columns, val_model.feature_importances_))

        if fill_only_na:
            unknown_mask = df[target_col].isna()
        else:
            unknown_mask = df.index

        if unknown_mask.any():
            X_unknown = df_encoded.loc[unknown_mask]
            df.loc[unknown_mask, target_col] = model.predict(X_unknown)

    return df, reports, feature_importances

def calculate_emissions_reductions(df, ecm_no, year):
#     Calculates the emissions reduction from the ECM in each given year. 
# This differs over time because baseline efficiency increases, leading to fewer fuel reductions. 
    to_return = np.zeros(len(df))
    for fuel_type in cnst.fuel_types:
        emissions_coeff = cnst.emissions_by_fuel_year[year][fuel_type] 
        to_return += np.minimum(df[f'{ecm_no}_{fuel_type}_Reduction_kBtu_{year}'], df[f'Adjusted_{cnst.fuel_type_crosswalk[fuel_type]}_{year}'] ) * emissions_coeff
    return to_return 
def get_years_for_NPV_calculation(year, delay = 0, num_years=15):
    """
    Returns a list of the years used to calculate NPV 
    """
    assert year in cnst.years_list, "Starting year for NPV calculation must be 2024, 2030, 2035, 2040, or 2050" 
    most_recent_year = year
    years_for_calculation = []
    for _year in range(year + delay, year + num_years):
        if _year in cnst.years_list:
            most_recent_year = _year
        years_for_calculation.append(most_recent_year)
    return years_for_calculation

def drop_dup_propID(df):
    # Rules for dropping propids: no duplicate PropID 
    # Parent property ID may indicate duplicate entries - but only if parent prop ID matches an existing ID 
    eligible_par_propids = df[df['ParPropID'] == df['PropID']]['ParPropID'].unique()
    duplicated_par_prop_id = df.duplicated(subset='ParPropID', keep=False)
    to_drop = duplicated_par_prop_id & df.ParPropID.isin(eligible_par_propids) & \
                    (df.ParPropID > 0) & (df['ParPropID'] != df['PropID'])
    df = df[~to_drop]
    # df = df[(df.PropID == 0) | (~df.duplicated(subset=['PropID','PropertyClass','Pathway','Program'], keep='first'))]
    df_with_duplicates = df[df.duplicated(subset=['PropID'], keep=False) & (df.ReportYear != 'Imputed')]
    df_no_duplicates = df[(~df.duplicated(subset='PropID', keep=False)) | (df.ReportYear == 'Imputed')]
    df_with_duplicates = df_with_duplicates.sort_values(by=['pathway','Program'], ascending=False )
    df_with_duplicates = df_with_duplicates[df_with_duplicates.PropertyClass.astype(str) != '0'] # Drop duplicate entries that were not merged to PLUTO 
    df_with_duplicates = df_with_duplicates.drop_duplicates(subset = ['PropID'] + list(cnst.fuel_type_crosswalk.values()), keep='first') # Drop entries with duplicated energy use 
    df_no_duplicates = pd.concat([df_no_duplicates, df_with_duplicates], ignore_index=True )
    return df_no_duplicates

def value_counts(list,value_label='Values', count_label='Count'):
    values, counts = np.unique(list, return_counts=True)
    return pd.DataFrame({value_label:values, count_label:counts}).sort_values(by=count_label, ascending=False)

def remove_outliers_by_group_from_list(df, group, var_list, handle_outliers='drop'):
    Q1_frame = df.groupby(group, group_keys=False)[var_list].quantile(0.25)
    Q3_frame = df.groupby(group, group_keys=False)[var_list].quantile(0.75)
    # Define a function to remove outliers within each property type group
    def find_outliers(row, var ):
        _group = row[group]
        if _group not in Q1_frame.index:
            _group = 'No Data' # Some Other, Vacant Land categories in 84 data 
        Q1 = Q1_frame.loc[_group, var]
        Q3 = Q3_frame.loc[_group, var]
        IQR = Q3 - Q1
        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR
        return (row[var] >= lower) & (row[var] <= upper)

    # Remove outliers within each PropertyClass group
    for var in var_list:
        this_find_outliers = lambda x: find_outliers(x, var)
        if handle_outliers == 'drop':
            df = df[df.apply(this_find_outliers, axis=1)]
        elif handle_outliers == 'nan':
            df[var] = np.where(df.apply(this_find_outliers, axis=1), df[var], np.nan)
        else:
            df[var + '_include'] = df.apply(this_find_outliers, axis=1)
    return df 

def get_AV_category(df, condo_coop_label = ''):
    """
    Given dataframe, states which properties are eligible for J-51 benefit 
    """
    return np.where(df.condo_coop.isin(['condo','coop']), 
                np.where(df['av_per_du'] <= 45000, 
                    f'1.{condo_coop_label} under 45k', np.where(df['av_per_du'] <= 60000, 
                f'2.{condo_coop_label} 45-60k', np.where(df['av_per_du'] <= 100000, 
                f'3.{condo_coop_label} 60-100k', f'4.{condo_coop_label} over 100k'))), 
            np.where(df.PropertyClass.str.contains('amily'), 
                        np.where(df.pathway == 0, 'Market-Rate Rentals',
                        np.where(df.pathway == 1, '2026-Deadline Rentals',
                                np.where(df.pathway == 2, '2035-Deadline Rentals',  
                                        np.where(df.pathway == 3, 'Article 321 Rental', 'Other Rental')))),
                                     'Commercial/Industrial'))
