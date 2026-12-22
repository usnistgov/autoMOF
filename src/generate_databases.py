import src.experiments_sql as esql
import numpy as np
import json

sqlite_file_name = "SQL Files/MOF_database1.db"
engine = esql.open_SQL_tables(sqlite_file_name)

unit_ops_df = esql.create_unitops_db_from_SQL(engine)
unit_ops_df.to_csv("SQL Files/generatedUnitOpsDf.csv")

reactor_df = esql.create_reactor_db_from_SQL(engine)
reactor_df.to_csv("SQL Files/generatedReactorDf.csv")

system_db = esql.create_system_db_from_SQL(engine)
with open("SQL Files/generatedSystemDb.txt", "w") as tf:
    tf.write(str(system_db))