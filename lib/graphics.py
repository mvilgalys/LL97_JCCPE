import plotly.graph_objects as go
import plotly.express as px

# Style - Figure Size (in pixels)
third_vertical_height = 236.995
horizontal_width = 535.5 
half_horizontal_width = 258.75
half_vertical_height = 355.5
vertical_height = 711
square_quarter_width = 258.75
square_quarter_height = 258.75
output_scale = 7.4375/5.58 # Translates plotly output into the right size for PDF layout. 

# Style - Colors

###############################################################################

#color scheme
color_orange_1 = "#FFB769"
color_orange_2 = "#F9D488"
color_yellow = "#F2F1A6"
color_green_1 = "#C9E9A4"
color_green_2 = "#9fe0a1"
color_green_2_text = "#84D787"
color_green_3 = "#7ec2af"
color_blue_1 = "#5ca3bd"
color_blue_2 = "#4f7097"
color_purple_1 = "#413c70"
color_grey_1 = "#B2B2B2"
color_grey_2 = "#7A7A7A"

color_purple_1_transparent = "rgba(65, 60, 112, 0.8)"
color_blue_2_transparent = "rgba(79, 112, 151, 0.7)"
color_blue_1_transparent = "rgba(92, 163, 189, 0.7)"
color_green_2_transparent = "rgba(132, 215, 135, 0.7)"
color_green_3_transparent = "rgba(126, 194, 175, 0.7)"
color_orange_1_transparent = "rgba(255, 203, 130, 0.9)"

color_purple_1_transparentLine = "rgba(65, 60, 112, 0.25)"
color_blue_2_transparentLine = "rgba(79, 112, 151, 0.3)"
color_blue_1_transparentLine = "rgba(92, 163, 189, 0.35)"

color_blue_2_transparentFill = "rgba(79, 112, 151, 0.15)"
color_blue_1_transparentFill = "rgba(92, 163, 189, 0.15)"
color_green_2_transparentFill = "rgba(132, 215, 135, 0.15)"
color_green_3_transparentFill = "rgba(126, 194, 175, 0.15)"

scenario_color = {"B0": "black",
                  "B1": color_purple_1,
                  "B2": color_blue_2,
                  "B3": color_blue_1
}   
sector_color = {"Buildings": color_yellow,
                "Transportation": color_green_2,
                "Waste": color_blue_1,
                "Wastewater Treatment":color_blue_2,
                "Other":color_purple_1,
}
ca_color = {"Building Emissions Limits": color_orange_2,
            "For-Hire Vehicle Electrification": color_yellow,
            "NYCHA Clean Heat For All Challenge": color_green_1,
            "Efficient & Electric New Builds": color_green_2,
            "Fuel Oil Phase-Out Mandates": color_green_3, 
            "Electric Vehicle Vision": color_blue_1,
            "Other":color_blue_2,
            "City Government Operations": color_purple_1
}
fuel_color = {"Electricity":color_orange_1,
              "Natural Gas":color_orange_2,
              "Vehicles - Diesel":color_yellow,
              "Vehicles - Gasoline":color_green_1,
              "Vehicles - Electric": color_green_2,
              "Transportation - Other": color_green_3,
              "Waste":color_blue_1,
              "Fuel Oil": color_blue_2,
              "Steam": color_purple_1
}
fuel_color_cg = {"Electricity":color_orange_1,
              "Natural Gas":color_orange_2,
              "Vehicles - Diesel":color_yellow,
              "Vehicles - Gasoline":color_green_1,
              "Vehicles - Electric": color_green_2,
              "Transportation - Other": color_green_3,
              "Waste & Wastewater":color_blue_1,
              "Fuel Oil": color_blue_2,
              "Steam": color_purple_1
}
agency_color = {"DOE":color_orange_2,
                "DEP":color_yellow,
                "DCAS Fleet":color_green_2,
                "H+H":color_green_3,
                "DOT": color_blue_1,
                "CIG":color_blue_2,
                "Other": color_purple_1
}
agency_color2 = {"DOE":color_orange_2,
                "DEP":color_yellow,
                "DCAS Fleet":color_green_2,
                "H+H":color_green_3,
                "Other": color_purple_1
}
portfolio_color = {"Other (88%)":color_green_2,
                   "City Government Operations (5%)":color_purple_1,
                   "HPD (4%)":color_blue_2,
                   "NYCHA (3%)":color_blue_1,"EDC (<1%)": color_yellow
}
color_accent_grey = "#e6e6e6"

aq_category_color = {"NYC Forecast": color_blue_2_transparent,
                     "+ Net-Zero Achievement": color_accent_grey}
aq_border_color = {"NYC Forecast": color_blue_2_transparent,
                     "+ Net-Zero Achievement": color_blue_2_transparent}
aq_border_width = {"NYC Forecast": 0.5,
                     "+ Net-Zero Achievement": 0.5}

# Style - Sort Order

###############################################################################

#sort order for legends 
ca_order = ["Building Emissions Limits",
            "For-Hire Vehicle Electrification",
            "NYCHA Clean Heat For All Challenge", 
            "Efficient & Electric New Builds", 
            "Fuel Oil Phase-Out Mandates", 
            "Electric Vehicle Vision",
            "Other",
            "City Government Operations"
]
comb_ca_other = ["Bus Lanes",
                 "School Bus Electrification",
                 "Bike Lanes",
                 "HPD Sustainability Design Guidelines",
                 "NYCHA PACT Program",
                 "NYCHA Solar Installations",
                 "Mandatory Citywide Curbside Organics Collection"]

fuel_order = ["Electricity",
              "Natural Gas",
              "Vehicles - Diesel",
              "Vehicles - Gasoline",
              "Vehicles - Electric",
              "Transportation - Other",
              "Waste",
              "Fuel Oil",            
              "Steam"
]
fuel_order_cg = ["Electricity",
              "Natural Gas",
              "Vehicles - Diesel",
              "Vehicles - Gasoline",
              "Vehicles - Electric",
              "Transportation - Other",
              "Waste & Wastewater",
              "Fuel Oil",            
              "Steam"
]
agency_order2 = ["DOE",
                "DEP",
                "DCAS Fleet",
                "H+H",
                "Other"
]
agency_order = ["DOE",
                "DEP",
                "DCAS Fleet",
                "H+H",
                "DOT",
                "CIG",
                "Other"
]
sector_order_cg = ["Buildings",
                   "Transportation",
                   "Waste",
                   "Wastewater Treatment",
                   "Other"
]

# Style - Patterns

###############################################################################

#patterns
sector_pattern = {"Buildings": "",
                  "Transportation": "",
                  "Waste": "",
                  "Wastewater Treatment":"",
                  "Other":""
}
ca_pattern = {"For-Hire Vehicle Electrification": "", 
              "Electric Vehicle Vision": "",
              "Fuel Oil Phase-Out Mandates": "", 
              "Efficient & Electric New Builds": "", 
              "Building Emissions Limits": "",
              "NYCHA Clean Heat For All Challenge": "", 
              "City Government Operations": "", 
              "Other": ""
}
fuel_pattern = {"Fuel Oil":"",
                "Biofuel":"",
                "Electricity":"",
                "Diesel":"",
                "Natural Gas":"",
                "Steam":"",
                "Waste": "",
                "Vehicles - Gasoline":"",
                "Vehicles - Hybrid":"",
                "Vehicles - Diesel":"",
                "Vehicles - CNG":"",
                "Vehicles - Electric":"",
                "Vehicles - Hydrogen":"",
                "Transportation - Other":"",
                "Vehicles":"",
                "Transportation - Other":"",
                "Waste & Wastewater":""
}
agency_pattern = {"DEP":"",
                  "DOE":"",
                  "H+H":"",
                  "DCAS Fleet":"",
                  "Solid Waste": "",              
                  "Other": ""
}

# Style - Legends

###############################################################################

#legend formats
figure_legendformat= dict(orientation="h",yanchor="bottom",y=1.02,font=dict(family="Arial",size=6))
figure_legendformat_h= dict(orientation="h",xanchor="center",x=0.5,font=dict(family="Arial",size=8), bgcolor = "rgba(0,0,0,0)") #horizontal, bottom
figure_legendformat_v= dict(orientation="v",yanchor="middle",y=0.5, font=dict(family="Arial",size=8), bgcolor = "rgba(0,0,0,0)") #vertical, right
figure_legend_traceorder_r="reversed"
figure_legend_traceorder_n = "normal"
figure_legend_itemwidth=30

figure_legendformat_aq= dict(orientation="h",xanchor="center",x=0.5,y=-0.25,font=dict(family="Arial",size=8), bgcolor = "rgba(0,0,0,0)") #horizontal, bottom

# Style - Markers

###############################################################################

#add_trace
markerfont=dict(family="Arial",size=12)
markerformat=dict(color=color_orange_1,size=5)
markerfont2=dict(color="black",family="Arial",size=6)
markerformat2=dict(color=color_green_2,size=5)

# Style - Fonts

###############################################################################

#update_layout
figure_font_family="Arial"
figure_font_color="black"

figure_title_font_family = "Arial"
figure_title_font_size=14
font=dict(
        family="Arial",
        size=8,
        color="black")

# Style - Axes

###############################################################################

#update_axes
axis_linecolor="black"
axis_tickfont=dict(size=8)
axis_line_width=1
#update_layout
figure_plot_bgcolor='white'
yaxis_title_ghg="<b>Annual GHG Emissions (tCO<sub>2</sub>e)</b>"
yaxis_title_pm="<b>PM<sub>2.5</sub> Emissions (tPM<sub>2.5</sub>)</b>"

# Style - Margins & Widths

###############################################################################

#update_layout
width_2col = 7.5*72
width_1col = 3.625*72
margin_right = dict(l=0, r=50, t=0, b=0)
margin_bottom = dict(l=0, r=0, t=0, b=50)
margin_bottom_show_right = dict(l=0, r=5, t=0, b=50)
margin_bottom_show_top = {"l": 0, "r": 5, "t": 5, "b": 45}

# Style - Line graphs

###############################################################################

# line formats
line_width = 2
line_historic = dict(color=color_grey_2, width=line_width)
line_ref = dict(color=color_purple_1_transparentLine, width=line_width)
line_ref2 = dict(color=color_purple_1, width=line_width)
line_bau3 = dict(color=color_blue_2_transparentLine, width=line_width)
line_bau4 = dict(color=color_blue_1_transparentLine, width=line_width)
line_bauca = dict(color=color_green_2, width=line_width)
line_cg = dict(color=color_blue_1, width=line_width)
line_forecast = dict(color=color_green_2, width=line_width)
line_target = dict(dash="dot", color=color_orange_1, width=line_width)
line_intensity = {"NYC": dict(color=color_green_3, width=line_width),
                  "Upstate NY": dict(color=color_blue_1, width=line_width),
                  "U.S.": dict(color=color_purple_1, width=line_width)}

#line label formats
label_size = 6
label_ref = dict(color=color_purple_1_transparent, family="Arial",size=label_size)
label_bau3 = dict(color=color_blue_2_transparent, family="Arial",size=label_size)
label_bau4 = dict(color=color_blue_1_transparent, family="Arial",size=label_size)
label_bauca = dict(color=color_green_2_transparent, family="Arial",size=label_size)
label_cg = dict(color=color_blue_1, family="Arial",size=label_size)
label_forecast = dict(color=color_green_2_text, family="Arial",size=label_size)
label_target = dict(color=color_orange_1, family="Arial",size=label_size)

#line label titles
title_ref = " <b>    Market Trends &<br>     Federal Policy</b>"
title_bau3 = " <b> + Planned Large-Scale Renewables</b>"
title_bau4 = " <b> + Additional State Policies</b>"
title_bau3_a = " <b> + Planned Large-Scale Renewables*</b>"
title_bau4_a = " <b> + Additional State Commitments**</b>"
title_bauca = " <b> + City Actions</b>"
title_forecast = " <b>    NYC Forecast</b>"
title_target = " <b>    NYC's Net-Zero<br>     Emissions by<br>     2050 Goal</b>"
callout_target = "Interim Science-Based<br>GHG Emissions Reductions Targets<br>Aligned With 1.5°C Trajectory"

title_bau4_aq = " <b> + State Policies</b>"

title_forecast_cg = " <b>    Planned Capital &<br>     Expense Projects</b>"
title_recforecast_cg = " <b> + 100% Renewable<br>    Electricity</b>"
title_target_cg = " <b>    LL97 Target</b>"