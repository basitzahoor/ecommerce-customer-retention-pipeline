import sqlite3
import pandas as pd
import numpy as np

#establish connection to the database
conn= sqlite3.connect("northwind2000.sqlite")
#write a raw SQL query to inspect all tables in the database

sql_query = """
SELECT 
    c.CustomerID,
    c.CompanyName,
    c.Country,
    COUNT(DISTINCT o.OrderID) AS TotalOrders,
    ROUND(SUM(od.UnitPrice * od.Quantity *(1-od.Discount)),2) AS LifetimeValue,
    MAX(o.OrderDate) AS LastOrderDate
FROM Customers c
JOIN Orders o ON c.CustomerID = o.CustomerID
JOIN [Order Details] od ON o.OrderID =od.OrderID
GROUP BY c.CustomerID,c.CompanyName,c.Country;       
"""
#sqlite_master - special hidden system inside sqlite db that stores the db schema- a dict of all tables,cols,relationships
#ececute the SQL query using pandas and load results into a Dataframe

df=pd.read_sql_query(sql_query,conn)
#close the connection 
conn.close()

# -- Python data transformation and churn analysis
#convert string dates to datetime objects
df['LastOrderDate']=pd.to_datetime(df["LastOrderDate"])

#identify the overall dataset snapshot date-max date 

snapshot_date=df["LastOrderDate"].max()

#calculate recency in days

df['Recency_Days']=(snapshot_date-df["LastOrderDate"]).dt.days

#apply churn flag (1 if inactive>90 days,otherwise 0 )

df['Churn_Status']=np.where(df['Recency_Days']>90 , "Churned","Active")

# -- RFM SEGMENTATION FUNCTION ----

def segment_customer(row):
    if row['Churn_Status']== 'Churned':
        if row['LifetimeValue']>10000:
            return 'At-Risk VIP'
        else:
            return 'Low-Value Inactive'
    else:
        if row['LifetimeValue']>10000:
            return 'VIP Champion'
        else:
            return 'Loyal Regular'

# Apply the custom function across rows 
df['Customer_Segment']=df.apply(segment_customer, axis=1)

#Revenue Impact Calculation
total_churned_revenue = df[df['Churn_Status']=='Churned']['LifetimeValue'].sum()

#print the results 
print(f"---Customer Retention Analysis ---")
print(f"Dataset Benchmark Date : {snapshot_date.strftime('%Y-%m-%d')}")
print(f"Total Churned Customer : {(df['Churn_Status']=='Churned').sum()}")
print(f'Total Revenue Lost/At Risk : ${total_churned_revenue:.2f}\n')

print("--- Customer Breakdown by segment ---")
print(df['Customer_Segment'].value_counts())

print("\n --- At-Risk VIPs Requiring Immediate Re-Engagement ---")
at_risk_vips=df[df['Customer_Segment']=='At-Risk VIP'][['CustomerID','CompanyName','LifetimeValue','Recency_Days']]
print(at_risk_vips)


#save cleaned dataset to csv for dashboard frontend
df.to_csv('processed_customer_data.csv',index=False)
print("\n Cleaned dataset saved as 'processed_customer_data.csv'")