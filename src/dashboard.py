import pandas as pd
import src.experiments_sql as esql
import src.sql_tables as mst
import time
import streamlit as st

@st.cache_resource
def get_engine():
    print("Opened SQL Table")
    sqlite_file_name = "SQL Files/MOF_database1.db"
    engine = esql.open_SQL_tables(sqlite_file_name)
    return engine

engine = get_engine()
# esql.react_sample(engine, [4, 0, 2], 8)
conn = st.connection('MOF_db', type='sql')
placeholder = st.empty()
for iterations in range(1000):
    conn = st.connection('MOF_db', type='sql')
    fluid_db = esql.create_fluid_db_from_SQL(engine)
    sample_db = esql.create_Cu_BTC_sample_db_from_SQL(engine)
    system_db = esql.create_system_db_from_SQL(engine)
    print("Created Fluid db")

    # unit_ops_df = esql.create_unitops_db_from_SQL(engine)
    # unit_ops_df.to_csv("SQL Files/genUnitOps.csv")
    # print("Created Unit Ops df")
    with placeholder.container():
        st.title("DISPLAYING REAL TIME TABLES")
        st.write("Fluid Database")
        st.json(fluid_db)
        st.write("Sample Database")
        st.json(sample_db)
        st.write("System Database")
        st.json(system_db)
        with conn.session as session:
            st.write("Fluid Event Log")
            sql_query = esql.get_table(engine, "fluideventlog")
            st.dataframe(sql_query)
            st.write("Fluid Config")
            sql_query = esql.get_table(engine, "fluidconfig")
            st.dataframe(sql_query)
            st.write("Task Schedule Table")
            sql_query = esql.get_table(engine, "taskschedule")
            st.dataframe(sql_query)
            st.write("Task Action Log")
            sql_query = esql.get_table(engine, "taskaction")
            st.dataframe(sql_query)
            st.write("Sample Info Table")
            sql_query = esql.get_table(engine, "sampleinfo")
            st.dataframe(sql_query)
            st.write("Sample Location Table")
            sql_query = esql.get_table(engine, "samplelocation")
            st.dataframe(sql_query)
                                    

        # st.write("Unit Ops Dataframe Generated")
        # st.dataframe(unit_ops_df)
        
        # sql_query = conn.query('select * from taskschedule')
        # st.dataframe(sql_query)
        st.write(f"Iterations: {iterations}")
        conn.reset()
        time.sleep(1)



# import streamlit as st
# from sqlalchemy import text

# # Create the SQL connection to pets_db as specified in your secrets file.
# conn = st.connection('pets_db', type='sql')

# # Insert some data with conn.session.
# with conn.session as s:
#     s.execute(text('CREATE TABLE IF NOT EXISTS pet_owners (person TEXT, pet TEXT);'))
#     s.execute(text('DELETE FROM pet_owners;'))
#     pet_owners = {'jerry': 'fish', 'barbara': 'cat', 'alex': 'puppy'}
#     for k in pet_owners:
#         s.execute(
#             text('INSERT INTO pet_owners (person, pet) VALUES (:owner, :pet);'),
#             params=dict(owner=k, pet=pet_owners[k])
#         )
#     s.commit()

# # Query and display the data you inserted
# pet_owners = conn.query('select * from pet_owners')
# st.dataframe(pet_owners)