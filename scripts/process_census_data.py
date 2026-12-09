"""
This script handles the raw input tables from the Peruvian census.
"""

import pandas as pd

DEFAULT_HEADERS = [
    "No",
    "Department",
    "Province",
    "District",
    "Total",
]  # these headers are contained in each table

# table-specific properties which must be respected during the processing
TABLE_PROPERTIES = {
    "home_by_cooking_fuel": {
        "skiprows": 6,
        "skipfooter": 7,
        "columns": [
            "Gas",
            "Firewood",
            "Natural Gas",
            "Electricity",
            "Coal",
            "Manure",
            "Other",
            "No Cooking",
        ],
    },
    "home_by_possession_of_appliances": {
        "skiprows": 6,
        "skipfooter": 6,
        "columns": [
            "Radio",
            "Sound Equipment",
            "TV",
            "Gas Cooker",
            "Microwave Oven",
            "Refrigerator/Freezer",
            "Washing Machine",
        ],
    },
    "home_by_possession_of_ict_goods_and_services": {
        "skiprows": 6,
        "skipfooter": 6,
        "columns": [
            "Computer",
            "Laptop",
            "Tablet",
            "Cell Phone",
            "Landline Phone",
            "Internet Connection (Fixed)",
            "Internet Connection (Mobile)",
            "Cable/Satellite TV",
        ],
    },
    "home_by_waste_removal_method": {
        "skiprows": 6,
        "skipfooter": 6,
        "columns": [
            "Municipal Collector",
            "Informal Collector",
            "Burning",
            "Burying",
            "Throwing on Abandoned Land",
            "Throwing into Waterbodies",
            "Feeding Animals",
        ],
    },
    "housing_by_electricity_origin": {
        "skiprows": 6,
        "skipfooter": 7,
        "columns": [
            "Public Energy Network",
            "Solar Energy",
            "Electric Diesel Generator",
            "Wind Energy",
            "Other",
            "No Electric Power",
        ],
    },
    "housing_by_excrement_removal_method": {
        "skiprows": 6,
        "skipfooter": 7,
        "columns": [
            "Public Drainage Network (inside house)",
            "Public Drainage Network (outside house)",
            "Outhouse",
            "Septic Well",
            "Blind Well",
            "Waterbodies",
            "Offline (decoupled from infrastructure)",
            "Others",
        ],
    },
    "housing_by_water_origin": {
        "skiprows": 6,
        "skipfooter": 7,
        "columns": [
            "Public Network",
            "Public Water Fountain",
            "Tank",
            "Groundwater",
            "Spring",
            "Waterbodies",
            "Others",
        ],
    },
    "population_by_health_insurance": {
        "skiprows": 6,
        "skipfooter": 6,
        "columns": [
            "Comprehensive Health Insurance (SIS)",
            "EsSalud (Social Health Insurance)",
            "Labour Insurance",
            "Private Health Insurance",
            "Other",
            "No Health Insurance",
        ],
    },
    "population_by_identity_card": {
        "skiprows": 6,
        "skipfooter": 5,
        "columns": [
            "With Personal ID",
            "Only Birth Certificate",
            "Only Residence Permit",
            "Only temporary Residence Permit",
            "No ID document",
        ],
    },
    "population_by_literacy": {
        "skiprows": 6,
        "skipfooter": 5,
        "columns": [
            "analphabetic",
            "alphabetic",
        ],
    },
    "population_by_school_attendance": {
        "skiprows": 6,
        "skipfooter": 5,
        "columns": [
            "Attendance",
            "No Attendance",
        ],
    },
}


def load_table(table_name: str) -> pd.DataFrame | None:
    """
    Load the census table termed table_name into a pd.DataFrame and return this instance.
    If the provided table_name is not featured, return None.
    """
    if table_name in TABLE_PROPERTIES:
        return pd.read_excel(
            f"input\\raw\\census\\{table_name}.xlsx",
            skiprows=TABLE_PROPERTIES[table_name]["skiprows"],
            skipfooter=TABLE_PROPERTIES[table_name]["skipfooter"],
            names=DEFAULT_HEADERS + TABLE_PROPERTIES[table_name]["columns"],
            header=None,
        )
    print(
        f"Failed to load table '{table_name}'. The argument 'table_name' can take the following values: {[_ for _ in TABLE_PROPERTIES]}."
    )


def append_deprivation_column(
    census_table: pd.DataFrame,
    deprivation_columns: list[str],
    method: str,
) -> None:
    """
    Append a pd.Series to the pd.DataFrame census_table, which represents the deproivation per district.
    The column names in deprivation_columns indicate which columns serve as proxies for deprivation.
    The method ("sum" or "mean") defines how the deprivation metric is calculated: "sum" adds up the values of the deprivation columns, whereas "mean" computes the mean.
    Use sum if the deprived columns are disjoint from each other and use mean if they overlap, i.e. if an entity could be counted in multiple columns.
    """
    if method == "sum":
        census_table["deprivation"] = (
            census_table.loc[:, [_ for _ in deprivation_columns]].sum(axis=1)
            / census_table["Total"]
        ) * 100
    elif method == "mean":
        deprivation_percentage_columns = []
        for deprivation_column in deprivation_columns:
            census_table[f"{deprivation_column}_percentage"] = (
                census_table[deprivation_column] / census_table["Total"]
            ) * 100
            deprivation_percentage_columns.append(
                f"{deprivation_column}_percentage"
            )
        census_table["deprivation"] = census_table.loc[
            :, [_ for _ in deprivation_percentage_columns]
        ].sum(axis=1) / len(deprivation_columns)
        for deprivation_percentage_column in deprivation_columns:
            del census_table[deprivation_percentage_column]


def calculate_deprivation(table_name: str) -> pd.DataFrame | None:
    """
    Calculate the deprivation metric for the census table named table_name.
    Return the table, including the column "deprivation", as a pd.DataFrame.
    If no table with the name table_name could be found, return None.
    """
    census_table = load_table(table_name)
    assert census_table is not None
    # datasets indicate zero-counts as '-', which must be converted to 0 for numerical analysis
    for column in census_table.columns:
        if column in TABLE_PROPERTIES[table_name]["columns"]:
            census_table.loc[census_table[column] == "-", column] = 0
            census_table[column] = census_table[column].astype("int")
    match table_name:
        case "home_by_cooking_fuel":
            # deprivation: percentage of homes which either use manure to cook or do not cook at all
            append_deprivation_column(
                census_table,
                ["Manure", "No Cooking"],
                "sum",
            )
            return census_table
        case "home_by_possession_of_appliances":
            # deprivation: mean of the percentages of homes which do not have access to a gas cooker and washing machine
            census_table["without gas cooker"] = (
                census_table["Total"] - census_table["Gas Cooker"]
            )
            census_table["without washing machine"] = (
                census_table["Total"] - census_table["Washing Machine"]
            )
            append_deprivation_column(
                census_table,
                ["without gas cooker", "without washing machine"],
                "mean",
            )
            return census_table
        case "home_by_possession_of_ict_goods_and_services":
            # deprivation: mean of the percentages of homes which do not have access to a cell phone, fixed and mobile internet connections
            census_table["without cell phone"] = (
                census_table["Total"] - census_table["Cell Phone"]
            )
            census_table["without internet connection (fixed)"] = (
                census_table["Total"]
                - census_table["Internet Connection (Fixed)"]
            )
            census_table["without internet connection (mobile)"] = (
                census_table["Total"]
                - census_table["Internet Connection (Mobile)"]
            )
            append_deprivation_column(
                census_table,
                [
                    "without cell phone",
                    "without internet connection (fixed)",
                    "without internet connection (mobile)",
                ],
                "mean",
            )
            return census_table
        case "home_by_waste_removal_method":
            # deprivation: percentage of homes which remove their waste by informal services or other unorganised means
            append_deprivation_column(
                census_table,
                [
                    "Informal Collector",
                    "Burning",
                    "Burying",
                    "Throwing on Abandoned Land",
                    "Throwing into Waterbodies",
                ],
                "sum",
            )
            return census_table
        case "housing_by_electricity_origin":
            # deprivation: percentage of households which have no access to electricity
            append_deprivation_column(
                census_table,
                ["No Electric Power"],
                "sum",
            )
            return census_table
        case "housing_by_excrement_removal_method":
            # deprivation: percentage of households which remnove their excrements by unhealthy means
            append_deprivation_column(
                census_table,
                [
                    "Outhouse",
                    "Waterbodies",
                    "Offline (decoupled from infrastructure)",
                ],
                "sum",
            )
            return census_table
        case "housing_by_water_origin":
            # deprivation: mean of the percentages of households which rely on water from insecure origins
            append_deprivation_column(
                census_table,
                [
                    "Groundwater",
                    "Spring",
                    "Waterbodies",
                ],
                "mean",
            )
            return census_table
        case "population_by_health_insurance":
            # deprivation: percentage of people which does not own health insurance
            append_deprivation_column(
                census_table,
                ["No Health Insurance"],
                "sum",
            )
            return census_table
        case "population_by_identity_card":
            # deprivation: percentage of people which cannot show identification to third parties
            append_deprivation_column(
                census_table,
                ["No ID document"],
                "sum",
            )
            return census_table
        case "population_by_literacy":
            # deprivation: percentage of people which cannot read or write
            append_deprivation_column(
                census_table,
                ["analphabetic"],
                "sum",
            )
            return census_table
        case "population_by_school_attendance":
            # deprivation: percentage of people which did not attend school between their 3rd and 24th year of life
            append_deprivation_column(
                census_table,
                ["No Attendance"],
                "sum",
            )
            return census_table


def get_deprivation_table() -> pd.DataFrame:
    """
    Get a pd.DataFrame which contains the deprivation metrics for all the properties in isolation and an aggregate
    deprivation proxy (column "deprivation") per district. The resulting pd.DataFrame contains all columns on district
    information and is indexed by the district number.
    """
    base_table = load_table("home_by_cooking_fuel")
    assert base_table is not None
    base_table = base_table.loc[:, DEFAULT_HEADERS[:-1]].set_index(
        "No"
    )  # exclude column "Total", as it varies based on the aggregation (households, people etc.)
    for census_table_name in TABLE_PROPERTIES:
        census_table = calculate_deprivation(census_table_name)
        assert census_table is not None
        census_table.set_index("No", inplace=True)
        census_table.rename(
            columns={"deprivation": f"deprivation_{census_table_name}"},
            inplace=True,
        )
        base_table = base_table.join(
            census_table.loc[:, f"deprivation_{census_table_name}"]
        )
    base_table["deprivation"] = base_table.loc[
        :,
        [
            column
            for column in base_table.columns
            if column.startswith("deprivation_")
        ],
    ].sum(
        axis=1
    )  # the aggregate deprivation index is the sum of all the sub-indices
    return base_table
