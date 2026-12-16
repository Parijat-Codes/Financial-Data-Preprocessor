import pandas as pd
import numpy as np
import streamlit as st
from pathlib import Path
import re
from io import BytesIO



# =========== Load Dataset ===========

def Load_Dataset(Uploaded_File) :
    extension = Path(Uploaded_File.name).suffix.lower()
    if extension == ".csv" :
        try :
            dataset = pd.read_csv(Uploaded_File, encoding = "utf-8-sig")
        except UnicodeDecodeError :
            Uploaded_File.seek(0)
            dataset = pd.read_csv(Uploaded_File, encoding = "latin1")
    elif extension in [".xlsx", ".xls"] :
        dataset = pd.read_excel(Uploaded_File)
    else :
        raise ValueError("Only CSV and Excel files are supported.")
    if dataset.empty :
        raise ValueError("The uploaded dataset is empty.")
    return dataset

# ============ Inspect Dataset ============

def Inspect_Dataset(dataset) :
    return {
        "Total Rows" : dataset.shape[0],
        "Total Columns" : dataset.shape[1],
        "Column Names" : list(dataset.columns),
        "Data Types" : dataset.dtypes.astype(str).to_dict(),
        "Missing Data" : dataset.isnull().sum().to_dict(),
        "Total Missing Values" : int(dataset.isnull().sum().sum()),
        "Duplicate Rows" : int(dataset.duplicated().sum())
    }

# =========== Clean Dataset ============

def Clean_dataset(dataset) :
    dataset = dataset.copy()

    # ------------ Standardizing Column Names -----------
    dataset.columns = [str(column).strip().lower().replace(" ", "_").replace("-", "_")
                       for column in dataset.columns]

    # ----------- Removing Duplicate Records -----------
    duplicate = int(dataset.duplicated().sum())
    dataset = dataset.drop_duplicates().reset_index(drop=True)
    return dataset, duplicate

# ========== Handling Missing Values ==========

def Handle_Missing_Values(dataset) :
    dataset = dataset.copy()

    # ---------- Missing Numbers Handling ----------
    numeric_data = dataset.select_dtypes(include = "number").columns
    for column in numeric_data :
        if dataset[column].isnull().sum() > 0 :
            median_val = dataset[column].median()
            dataset[column] = dataset[column].fillna(median_val if pd.notna(median_val) else 0)

    # ---------- Missing Text Handling ---------- 
    text_data = dataset.select_dtypes(exclude = "number").columns
    for column in text_data :
        if dataset[column].isnull().sum() > 0 :
            dataset[column] = dataset[column].fillna("Unknown")
    remaining_missing = int(dataset.isnull().sum().sum())
    return dataset, remaining_missing

# ========== Final Valid Dataset ==========

def Final_Dataset(dataset) :
    if dataset.empty :
        return False, "Failed - Dataset is empty !"
    elif dataset.duplicated().any() :
        return False, "Warning - Duplicate values remain !"
    elif dataset.isnull().sum().sum() > 0 :
        return False, "Warning - Missing values remain !"
    else :
        return True, "Passed - Dataset is clean and ready !"


# ============= Main Program ==================

# ========== Excel Download ==========
def Create_Excel(dataset) :
    Output = BytesIO()
    with pd.ExcelWriter(Output, engine = "openpyxl") as writer :
        dataset.to_excel(writer, index = False, sheet_name = "Cleaned Data")
    Output.seek(0)
    return Output.getvalue()

# ========== UI Creation =========

st.set_page_config(page_title = "Financial Data Preprocessor", layout = "wide")
st.title("Financial Data Preprocessor")
st.write("Upload a CSV or Excel dataset to inspect, clean, and export it.")
Uploaded_File = st.file_uploader("Upload Dataset", type =["csv", "xls", "xlsx"])
if Uploaded_File is not None :
    try :
        Raw_Data = Load_Dataset(Uploaded_File)
        Raw_Stats = Inspect_Dataset(Raw_Data)
        st.subheader("Raw Dataset Overview.")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Rows", Raw_Stats["Total Rows"])
        col2.metric("Total Columns", Raw_Stats["Total Columns"])
        col3.metric("Missing Values", Raw_Stats["Total Missing Values"])
        col4.metric("Duplicate Values", Raw_Stats["Duplicate Rows"])
        with st.expander("Preview Raw Data And Column Details") :
            st.dataframe(Raw_Data.head(10), use_container_width = True)
            st.write("Missing Values per Column :", Raw_Stats["Missing Data"])
            st.write("Data Types :", Raw_Stats["Data Types"])

        Cleaned_Data, Duplicates_Removed = Clean_dataset(Raw_Data)
        Final_Data, Remaining_Missing = Handle_Missing_Values(Cleaned_Data)
        Is_Valid, Status_Message = Final_Dataset(Final_Data)
        st.subheader("Cleaning and Validation Results.")
        C1, C2, C3 = st.columns(3)
        C1.metric("Final Rows", Final_Data.shape[0])
        C2.metric("Duplicate Removed", Duplicates_Removed)
        C3.metric("Remaining Missing", Remaining_Missing)
        if Is_Valid :
            st.success(Status_Message)
        else :
            st.warning(Status_Message)
        st.dataframe(Final_Data.head(10), use_container_width = True)

        st.subheader("Download Cleaned Dataset")
        Basic_Name = Path(Uploaded_File.name).stem
        Download_col1, Download_col2 = st.columns(2)
        with Download_col1 :
            st.download_button(label = "Download as CSV",
                               data = Final_Data.to_csv(index = False).encode("utf-8"),
                               file_name= f"Cleaned_{Basic_Name}.csv",
                               mime = "text/csv")
        with Download_col2 :
                    st.download_button(label = "Download as Excel",
                                       data = Create_Excel(Final_Data),
                                       file_name= f"Cleaned_{Basic_Name}.xlsx",
                                       mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as error :
        st.error(f"Error processing file : {error}")                