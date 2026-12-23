
import streamlit as st
import pandas as pd
from ucimlrepo import fetch_ucirepo

# Page configuration
st.set_page_config(
    page_title="Student Performance",
    page_icon="🎓",
    layout="wide"
)

# Application title
st.title("🎓 Student Performance Dashboard")
st.write("Explore the Student Performance Dataset")

# Fetch dataset
@st.cache_data
def load_data():
    student_performance = fetch_ucirepo(id=320)

    X = student_performance.data.features
    y = student_performance.data.targets

    df = pd.concat([X, y], axis=1)

    return df

df = load_data()

# Dataset information
st.subheader("Dataset Information")

col1, col2, col3 = st.columns(3)

col1.metric("Total Rows", df.shape[0])
col2.metric("Total Columns", df.shape[1])
col3.metric("Total Records", len(df))

# Display dataset shape
st.subheader("Dataset Shape")
st.write(df.shape)

# Display first 5 rows
st.subheader("First 5 Rows")
st.dataframe(df.head(), use_container_width=True)

# Display complete dataset
st.subheader("Complete Dataset")
st.dataframe(df, use_container_width=True)

# Display DataFrame length
st.subheader("Length of DataFrame")
st.write(len(df))
