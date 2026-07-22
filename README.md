# LL97_JCCPE
Building-level model estimating compliance with Local Law 97, to accompany the paper "Affordability and equity in New York City’s building performance standard" (2026). Note that this code does not replicate the results from the paper, but rather shows the most recent model run as of July 2026 incorporating data released after the paper submission (including property owners contesting their compliance pathway, resulting in fewer rental properties facing emissions limits).

The code for this analysis is divided into stages within the Code folder. The first three prepare a dataset for analysis, the fourth conducts the simulation exercise to find buildings' decisions, and the fifth outputs formatted data summaries and visuals.

All required packages are listed in requirements.p 

This analysis exclusively relies on publicly available datasets; many of these are too large to be included in this repository. Several are downloaded directly in the code, but some more require manual processing: 
- Map files: 
    - MapPLUTO available at https://www.nyc.gov/content/planning/pages/resources/datasets/mappluto-pluto-change, saved at Step1/Inputs/maps/nyc_mappluto_24v4_unclipped_shp/
    - NYS Utility Service Territories, available at https://data.ny.gov/Energy-Environment/NYS-Electric-Utility-Service-Territories-Map/q5m9-rahr, saved at Step2/Inputs/NYS_Gas_Utility_Service_Territories.geojson
    - NYC Council District data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/nyccwi_24c/
    - NYS Assembly District data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/nyadwi_24d/
    - NYS Senate District data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/nysswi_24d/
    - NYC Congressional District data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/nycgwi_24d2/
    - NYC Community District data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/nycdwi_24d/
    - Census Tract data available at https://www.nyc.gov/content/planning/pages/resources#datasets, saved at Step1/Inputs/maps/census_tract/
- NYC Property Tax data, available at https://www.nyc.gov/site/finance/property/property-assessments.page, and saved at Step1/Inputs/Property_Valuation_and_Assessment_Data.csv
- LL87 data: both 2019 onwards and pre-2018 files available at https://data.cityofnewyork.us/Environment/LL87-Energy-Audit-Data/au6c-jqvf/about_data, saved at Step2/Inputs/LL87_2019-2024.xlsx and Step2/Inputs/LL87_data_through_2018.csv 
- Housing and Vacancy Survey Results, both all units and occupied units, available at https://www.nyc.gov/site/hpd/about/research.page, saved at Step2/Inputs/allunits_puf_23.csv and Step2/Inputs/occupied_puf_23.csv
- Building footprints, available at https://data.cityofnewyork.us/City-Government/BUILDING/5zhs-2jue/about_data, saved at Step3_Retrofits/Inputs/building_footprints/Building Footprints.geojson 
- Median income by community district, available by searching for data table S1903 at https://data.census.gov/table?q=S1903, saved at Step5_Output/Inputs/Step5_Output/Inputs/ACSST5Y2023.S1903-Data.csv