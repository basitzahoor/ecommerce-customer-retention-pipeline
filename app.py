import pandas as pd
import streamlit as st

#Set page title and wide layout

st.set_page_config(
    page_title='Customer Retention Dashboard',layout='wide'
)

#title and header
st.title("E-Commerce Customer Retention and Churn Analytics")
st.write("Intractive executive view monitoring customer lifetime value risk, and lost revenue. ")

#load data from pipeline export
@st.cache_data
def load_data():
    return pd.read_csv("processed_customer_data.csv")

df=load_data()

#-- SIDEBAR FILTERS ---
st.sidebar.header('Filter Options')
#add a ulti select box in the sidebar
selected_countries=st.sidebar.multiselect(
    "Seelect Country : ",
    options=df['Country'].unique(),
    default=df['Country'].unique()
)
filtered_df=df[df['Country'].isin(selected_countries)]
st.write(f"Displaying **{len(filtered_df)}** records matching selection. ")

#create 4 equal cols for high-level metrics
col1,col2,col3,col4 = st.columns(4)

#calculate dynamic matrics using filtered_df
total_customers = len(filtered_df)
churned_count=(filtered_df['Churn_Status']=="Churned").sum()

#avoid division by zero if all countries are unselected

churn_rate=(
    (churned_count/total_customers * 100 ) if total_customers > 0 else 0
)

at_risk_revenue = filtered_df[filtered_df['Customer_Segment']=="At-Risk VIP"]['LifetimeValue'].sum()

#Populate each col with a styled metric card

col1.metric(label="Total Customers ", value=f"{total_customers}")
col2.metric(label="Churned Customers ",value=f"{churned_count}")
col3.metric(label="Churn Rate ",value=f"{churn_rate:.1f}%")
col4.metric(label="At-Risk VIP Revenue ",value=f"${at_risk_revenue:,.2f}")

#create 2 col layout for chart and tables
left_col,right_col=st.columns(2)
#left col- customer segment distribution chart
with left_col:
    st.subheader("Customer Count by Segment")
    #count how many customers fall into each segment
    segment_counts=filtered_df['Customer_Segment'].value_counts()
    #display as a native streamlit barchart
    st.bar_chart(segment_counts)

with right_col:
    st.subheader("High-Priority At-Risk VIPs")
    #filter for ONLY At-Risk VIPs and pick clean display cols
    at_risk_table=filtered_df[
        filtered_df['Customer_Segment']=="At-Risk VIP"
                              ][['CompanyName','Country','LifetimeValue','Recency_Days']]
    
    #display as an intractive sortable data table
    st.dataframe(at_risk_table,use_container_width=True)
    

