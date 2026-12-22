import sys
# sys.path.append("C://Users//asm6//drmxlt//drmxlt//")
sys.path.append("C://Users//drmxlt//Documents//Cu_BTC_synth_control_test//")

import pandas as pd
pd.set_option('display.max_rows', 500)
pd.set_option('display.max_columns', 500)
pd.set_option('display.width', 1000)

from src.experiments import Ternary_colordemo, Cu_BTC
from src.moving_vials import Move_Sample, find_open_vial_rack_addresses, Premove_Check_, find_open_reactor_addresses
from src.moving_vials import force_Move_Vial
from src.unit_operation import Add_fluids, unwrap_unit_ops_df, main
from src.system_db_setup import create_system_db, machine_key_checkout, machine_key_release, machine_key_available
from src.op_scheduler_timebudget import create_unit_ops_df, assign_reactors, solve_job_shop_schedule, interleave_reactor_preheating
# from src.op_launcher import launch_scheduled_ops, execute_scheduled_ops
from src.starting_reactors import hold_temp
from src.fluid_dispensing import Syringe_Pump_Fluid
# from north import NorthC9
import json
from src.dummy_c9 import dummy_c9
from src.dummy_t2 import dummy_t2



from src.north_simple_camera import SimpleCamera, SimplePhoto
import time
from time import sleep

import asyncio
import numpy as np

import src.experiments_sql as esql

np.random.seed(1)
# np.random.seed(3)

# c9 = NorthC9(addr="sim")
# c9 = NorthC9('A',network_serial="AU06D2C0")  # instantiate a C9 controller object with C9 network address A-
c9 = dummy_c9()

# c9.default_vel=15
c9.default_vel=7

# t2=NorthC9('B',network=c9.network)
t2 = dummy_t2()

sleep(0.2)
cam = SimpleCamera(0)
sleep(0.2)

example = Cu_BTC()
batch_num = 0

engine = esql.initialize_SQL_tables()
esql.initialize_component_table(engine)
esql.initialize_fluids(engine, example.fluid_db, batch_num)
esql.initialize_component_actions(engine)
esql.initialize_session_history(engine, batch_num)
esql.initialize_lab_telemetry(engine)
esql.create_new_batch(engine, example.sample_db, batch_num)
esql.create_new_balasts(engine, batch_num, num_balasts= 3)

# c9 = dummy_c9()
# t2 = c9
# cam = c9
num_reactors = 1
unit_ops_df, op_order = create_unit_ops_df(example.sample_db, True, True, False, False, False, batch_num)
print("Created Unit Ops DF")

unit_ops_df, reactor_df = assign_reactors(unit_ops_df, num_reactors, 4, batch_num)
print("Assigned Reactors")
# print(unit_ops_df)
# reactor_df.reset_index(drop= True).to_csv("SQL Files/reactorIndexReset.csv")
esql.initialize_reactor_use(engine, reactor_df.reset_index(drop= True), batch_num)

unit_ops_df = solve_job_shop_schedule(unit_ops_df, num_reactors)
print("Solved Constraint Satisfaction Problem")

unit_ops_df = interleave_reactor_preheating(unit_ops_df, 10)
print("Interleaved preheating")
esql.initialize_task_schedules(engine, unit_ops_df)
esql.initialize_task_actions(engine)
esql.initialize_reactor_telemetry(engine)

print(unit_ops_df)
fluid_keys = example.fluid_db.keys()
for key in fluid_keys:
    # example.fluid_db[key].set_engine(engine)
    example.fluid_db[key].set_initializing(False)

sample_keys = example.sample_db.keys()
for key in sample_keys:
    example.sample_db[key].set_initializing(False)

# Creating system_db late so that the creation of the dictionary is after the component tables are created. 
# This is to allow sql_auto_updating the cover the creation of some component actions.
system_db = create_system_db()
# system_db.set_initializing(False)

# system_db['fresh_pipettes'].set_initializing(False)
# for row_array in system_db['fresh_pipettes']:
#     row_array.set_initializing(False)

# system_db['fresh_needles'].set_initializing(False)
# for row_array in system_db['fresh_needles']:
#     row_array.set_initializing(False)

# system_db["left_rack_assignments"].set_initializing(False)
# for row_array in system_db["left_rack_assignments"]:
#     row_array.set_initializing(False)

# system_db["right_rack_assignments"].set_initializing(False)
# for row_array in system_db["right_rack_assignments"]:
#     row_array.set_initializing(False)

num_blocks = 8
num_reactors = 4
for block in range(num_blocks):
    system_db["reactor"][block].set_initializing(False)
    for reactor in range(num_reactors):
        system_db["reactor"][block][reactor].set_initializing(False)

system_db["KeyRing"].set_initializing(False)


example.unit_ops_df = unit_ops_df
example.reactor_df = reactor_df
time.sleep(30)

print("Starting main")
results = None
try:
    results = asyncio.run(main(unwrap_unit_ops_df(unit_ops_df, c9, t2, cam, system_db, example)))
except KeyboardInterrupt:
    print("Keyboard Interrupt. Saving and displaying databases: ")
    print("System_db: ", system_db)
    with open("SQL Files/SystemDb.txt", "w") as tf:
        tf.write(str(system_db))

    with open("SQL Files/SampleDb.txt", "w") as tf:
        tf.write(str(example.sample_db))
    
    print("SYSTEM DB SET TEMPERATURE DTYPE: ", type(system_db["reactor"][0]["Set Temperature (C)"]))
    # print("Sample_db: ", example.sample_db)
    # print("Fluid_db: ", example.fluid_db)
    example.unit_ops_df.to_csv("SQL Files/exitUnitOpsDf.csv")
    example.reactor_df.to_csv("SQL Files/exitReactorDf.csv")
    # unit_ops_df.to_csv("SQL Files/nonExampleunitOpsDf.csv")

print("DONE!!!!!!!!!!!!")
# print(system_db["KeyRing"])

#Set the reactor back to room temperature
hold_temp(t2, 0, 20)


###############################################################################
###############################################################################

# async def use_arm_clamp(system_db, task_id):
#     """Task that uses 'Arm&Clamp'."""
#     try:
#         system_db = await machine_key_checkout(system_db, "Arm&Clamp")
#         print(f"Task {task_id} using Arm&Clamp")
#         await asyncio.sleep(30)  # Simulate work
#     finally:
#         system_db = await machine_key_release(system_db, "Arm&Clamp")
#         print(f"Task {task_id} released Arm&Clamp")
#     return system_db

# async def use_reactor_0_0(system_db, task_id):
#     """Task that uses 'Reactor_0' component 0."""
#     try:
#         system_db = await machine_key_checkout(system_db, "Reactor_0", 0)
#         print(f"Task {task_id} using Reactor_0_0")
#         await asyncio.sleep(30)  # Simulate work
#     finally:
#         system_db = await machine_key_release(system_db, "Reactor_0", 0)
#         print(f"Task {task_id} released Reactor_0_0")
#     return system_db


# async def main():

#     tasks = [
#         use_arm_clamp(system_db, 1),
#         use_arm_clamp(system_db, 2),
#         use_reactor_0_0(system_db, 3)
#     ]


#     # Run tasks concurrently
#     results = await asyncio.gather(*tasks, return_exceptions=True)

#     # Check for exceptions
#     for result in results:
#         if isinstance(result, Exception):
#             print(f"Task raised an exception: {result}")

# start_time = time.perf_counter()
# print(system_db["KeyRing"])

# asyncio.run(main())

# end_time = time.perf_counter()
# elapsed_time = end_time - start_time
# print(f"Operations completed in {elapsed_time:.4f} seconds (wall-clock time).")

# print("DONE")
# print(system_db["KeyRing"])