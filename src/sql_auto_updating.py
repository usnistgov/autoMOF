from typing import Any, Iterable

import pandas as pd
from pandas.core.indexing import _iLocIndexer, _LocIndexer 
import src.experiments_sql as esql
import src.sql_tables as mst
from sqlmodel import Session, select
import numpy as np
# Get the Pipette and Vial Rack Arrays to match indexes to array positions
from src.pipette_traking import pipette_array, needle_array
from src.vial_tracking import vial_rack_left_array, vial_rack_right_array

sqlite_file_name = "SQL Files/MOF_database1.db"
ENGINE = esql.open_SQL_tables(sqlite_file_name)
class InternalFluidDict(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    # def set_engine(self, engine):
    #     self.engine = engine

    def set_initializing(self, initializing):
        self.initializing = initializing
    
    def __getitem__(self, key):
        value = dict.__getitem__(self, key)
        # print("Used get command")
        return value

    def __setitem__(self, key, value):
        if not self.initializing:
            with Session(ENGINE) as session:
                if key == "Volume (mL)":
                    purge_status = dict.__getitem__(self, "Purged")
                    volume = value
                    # Relating the fluid name to the fluid key.
                    fluid_name = dict.__getitem__(self, "Fluid Name")
                    # There could be multiple found configs for each batch, 
                    # but they will all have the same key.
                    fluid_key = session.exec(select(mst.FluidConfig.key)
                                            .where(mst.FluidConfig.name == fluid_name)).first()
                    esql.append_fluid_event(ENGINE, purge_status, volume, fluid_key)
                    dict.__setitem__(self, key, value)

                elif key == "Purged":
                    purge_status = value
                    volume = dict.__getitem__(self, "Volume (mL)")
                    # Relating the fluid name to the fluid key.
                    fluid_name = dict.__getitem__(self, "Fluid Name")
                    # There could be multiple found configs for each batch, 
                    # but they will all have the same key.
                    fluid_key = session.exec(select(mst.FluidConfig.key)
                                            .where(mst.FluidConfig.name == fluid_name)).first()
                    esql.append_fluid_event(ENGINE, purge_status, volume, fluid_key)

                else:
                    Exception("Real time update of static value.")
        dict.__setitem__(self, key, value)

class InternalSampleDict(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    # def set_engine(self, engine):
    #     self.engine = engine

    def set_initializing(self, initializing):
        self.initializing = initializing
    
    def __getitem__(self, key):
        value = dict.__getitem__(self, key)
        # print("Used get command")
        return value

    def __setitem__(self, key, value):
        if not self.initializing:
            with Session(ENGINE) as session:
                sample_id = dict.__getitem__(self, "Sample ID")
                if key == "Address":
                    component = session.exec(select(mst.Component)
                                                  .where(mst.Component.loc0 == int(value[0]), 
                                                         mst.Component.loc1 == int(value[1]), 
                                                         mst.Component.loc2 == int(value[2]))).one()
                    sample = session.exec(select(mst.SampleInfo).where(mst.SampleInfo.sample_id == sample_id)).one()
                    task_action = session.exec(select(mst.TaskAction).order_by(mst.TaskAction.timestamp.desc()).where(mst.TaskAction.task_status == "Running", 
                                                                        mst.TaskAction.sample_id == sample.id)).first()
                    esql.append_sample_location(ENGINE, component.name, sample_id, task_action.task_schedule_id)

                elif key == "Empty Weight":
                    esql.set_empty_weight(ENGINE, value, sample_id)

                elif key == "Weighed Composition (g)":
                    esql.set_weighed_compositions(ENGINE, value, sample_id)

                elif key == "Barcode":
                    esql.set_barcode(ENGINE, value, sample_id)

                else:
                    print("HIT AN EXCEPTION INSIDE INTERNAL SAMPLE DICT. unknown key: ", key)
                    Exception("Real time update of static value.")
        dict.__setitem__(self, key, value)

# Dictionaries for system_db
class SystemDict(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        if not self.initializing:
            if key == 'gripper_occupied':
                comp_address = [2, 0, 0] # Gripper address
                task = None # Placeholder
                if value == True:
                    occupancy = "GRIPPER OCCUPIED"
                else:
                    occupancy = "Empty"
                esql.append_component_action(ENGINE, status= None, occupancy= occupancy, 
                                             mutex= None, comp_address= comp_address, task_id= task)

            elif key == 'gripper_status':
                comp_address = [2, 0, 0] # Gripper address
                task = None # placeholder
                esql.append_component_action(ENGINE, status= value, occupancy= None, 
                                             mutex= None, comp_address= comp_address, task_id= task)

            elif key == 'clamp_status':
                comp_address = [3, 0, 0] # Clamp address                
                task = None # placeholder
                esql.append_component_action(ENGINE, status= value, occupancy= None, 
                                             mutex= None, comp_address= comp_address, task_id= task)

            elif key == 'clamp_assignment':
                comp_address = [3, 0, 0] # Clamp address                
                task = None # placeholder
                esql.append_component_action(ENGINE, status= None, occupancy= value, 
                                             mutex= None, comp_address= comp_address, task_id= task)

            else: 
                print("System db set other item key: ", key)
                print("System db set other item value: ", value)

        return super().__setitem__(key, value)

    # def __getitem__(self, key):
    #     print("System db get item key: ", key)
    #     return super().__getitem__(key)

class InternalPipetteRack(np.ndarray):
    def __new__(cls, shape):
        result = np.ndarray.__new__(InternalPipetteRack, shape= shape, dtype= np.dtype(int))
        result.row = None
        result.initializing = True
        return result

    def __array_finalize__(self, obj):
        if obj is None:
            return
        self.row = getattr(obj, 'row', None)
        self.initializing = getattr(obj, 'initializing', None)

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __getitem__(self, key):
        internal_array = super().__getitem__(key)
        if type(internal_array) == InternalPipetteRack:
            internal_array.row = key
        return internal_array
    
    def __setitem__(self, key, value):
        if not self.initializing:
            print("PIPETTE SET ITEM")
            if type(key) == np.ndarray:
                indices = np.argwhere(key)
            else:
                indices = [[self.row, key]]
            
            for index in indices:
                pipette_idx = pipette_array[index[0]][index[1]]
                esql.check_out_pipette(ENGINE, pipette_idx, None)

        self.row = None
        return super().__setitem__(key, value)

def create_internal_pipette_rack(loaded_rack):
    rack_shape = loaded_rack.shape
    vial_rack = InternalPipetteRack(rack_shape)
    rows, cols = rack_shape
    for row in range(rows):
        for col in range(cols):
            vial_rack[row][col] = loaded_rack[row][col]
    return vial_rack

class InternalNeedleRack(np.ndarray):
    def __new__(cls, shape):
        result = super().__new__(InternalNeedleRack, shape= shape, dtype= np.dtype(int))
        result.row = None
        result.initializing = True
        return result
    
    def __array_finalize__(self, obj):
        if obj is None:
            return
        self.row = getattr(obj, 'row', None)
        self.initializing = getattr(obj, 'initializing', None)

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __getitem__(self, key):
        internal_array = super().__getitem__(key)
        if type(internal_array) == InternalNeedleRack:
            internal_array.row = key
        return internal_array
    
    def __setitem__(self, key, value):
        if not self.initializing:
            print("NEEDLE SET ITEM")
            if type(key) == np.ndarray:
                indices = np.argwhere(key)
            else:
                indices = [[self.row, key]]
            
            for index in indices:
                pipette_idx = needle_array[index[0]][index[1]]
                esql.check_out_needle(ENGINE, pipette_idx, None)

        self.row = None
        return super().__setitem__(key, value)

def create_internal_needle_rack(loaded_rack):
    rack_shape = loaded_rack.shape
    vial_rack = InternalNeedleRack(rack_shape)
    rows, cols = rack_shape
    for row in range(rows):
        for col in range(cols):
            vial_rack[row][col] = loaded_rack[row][col]
    return vial_rack


class InternalVialRack(np.ndarray):
    def __new__(cls, shape, side):
        result = super().__new__(InternalVialRack, shape= shape, dtype= np.dtypes.StringDType)
        result.row = None
        result.side = side
        result.initializing = True
        return result

    def __array_finalize__(self, obj):
        if obj is None:
            return
        self.row = getattr(obj, 'row', None)
        self.side = getattr(obj, 'side', None)
        self.initializing = getattr(obj, 'initializing', None)
    
    def set_initializing(self, initializing):
        self.initializing = initializing

    def __getitem__(self, key):
        # print("Vial Rack get item key: ", key)
        internal_array = super().__getitem__(key)
        if type(internal_array) == InternalVialRack:
            internal_array.row = key
            internal_array.side = self.side
        return internal_array
    
    def __setitem__(self, key, value):
        # print("Vial Rack set item key: ", key)
        # print("Vial Rack set item value: ", value)
        # print("Row: ", self.row)
        # print("Column: ", key)
        # print("Column dtype: ", type(key))
        if not self.initializing:
            if type(key) == np.ndarray:
                indices = np.argwhere(key)
            else:
                indices = [[self.row, key]]
            
            for index in indices:
                if value == "Empty":
                    mutex = "Available"
                else:
                    mutex = "Occupied"
                if self.side == "left":
                    vial_idx = vial_rack_left_array[index[0]][index[1]]
                    esql.update_vial_rack(ENGINE, [1, 0, vial_idx], None, value, mutex)
                elif self.side == "right":
                    vial_idx = vial_rack_right_array[index[0]][index[1]]
                    esql.update_vial_rack(ENGINE, [1, 1, vial_idx], None, value, mutex)
                else:
                    print("Warning, Vial Rack Side not set")
        self.row = None
        return super().__setitem__(key, value)

def create_internal_vial_rack(loaded_rack, side):
    rack_shape = loaded_rack.shape
    vial_rack = InternalVialRack(rack_shape, side= side)
    rows, cols = rack_shape
    for row in range(rows):
        for col in range(cols):
            if loaded_rack[row][col] == 1:
                vial_rack[row][col] = "Unassigned"
            else:
                vial_rack[row][col] = "Empty"
    return vial_rack

class InternalReactorBlock(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        if not self.initializing:
            if key == "Meas. Temperature (C)":
                print("Reactor block key: ", key)
                print("Reactor block value: ", value)
                block_num = dict.__getitem__(self, "Block ID")
                comp_address = [4, block_num, None]
                task = None # Placeholder
                # Using the status and occupancy columns incorrectly to store the set temperature in sql.
                esql.append_component_action(ENGINE, status= key, occupancy= value, 
                                            mutex= None, comp_address= comp_address, task_id= task)
            elif key == "Set Temperature (C)":
                print("Reactor block key: ", key)
                print("Reactor block value: ", value)
                block_num = dict.__getitem__(self, "Block ID")
                comp_address = [4, block_num, None]
                task = None # Placeholder
                # Using the status and occupancy columns incorrectly to store the set temperature in sql.
                esql.append_component_action(ENGINE, status= key, occupancy= value, 
                                            mutex= None, comp_address= comp_address, task_id= task)
            else: 
                print("Reactor block key: ", key)
                print("Reactor block value: ", value)
        return super().__setitem__(key, value)

class InternalReactor(dict):
    def __init__(self):
        self.initializing = True
        self.block = -1
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        if not self.initializing:
            if key == "Assignment":
                reactor_num = dict.__getitem__(self, "Position")
                comp_address = [4, self.block, reactor_num]
                task = None # placeholder
                esql.append_component_action(ENGINE, status= None, occupancy= value, 
                                            mutex= None, comp_address= comp_address, task_id= task)
            elif key == "Hat Status":
                reactor_num = dict.__getitem__(self, "Position")
                comp_address = [4, self.block, reactor_num]
                task = None # placeholder
                combined_status = key + " " + value
                esql.append_component_action(ENGINE, status= combined_status, occupancy= None, 
                                            mutex= None, comp_address= comp_address, task_id= task)
            else:
                print("Reactor key: ", key)
                print("Reactor value: ", value)
        return super().__setitem__(key, value)


class InternalCentrifuge(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        if not self.initializing:
            if key == "Assignment":
                centrifuge_num = dict.__getitem__(self, "Position")
                comp_address = [6, 0, centrifuge_num]
                task = None # placeholder
                esql.append_component_action(ENGINE, status= None, occupancy= value, 
                                            mutex= None, comp_address= comp_address, task_id= task)
            else:
                print("Centrifuge key: ", key)
                print("Centrifuge value: ", value)
        return super().__setitem__(key, value)

class InternalBalast(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        if not self.initializing:
            with Session(ENGINE) as session:
                if key == "Address":
                    balast_id = dict.__getitem__(self, "Name")
                    component = session.exec(select(mst.Component)
                                                    .where(mst.Component.loc0 == int(value[0]), 
                                                            mst.Component.loc1 == int(value[1]), 
                                                            mst.Component.loc2 == int(value[2]))).one()
                    esql.append_balast_location(ENGINE, component.name, balast_id)
        return super().__setitem__(key, value)

# def create_balast_info(batch_num, num_balast = 3):
#     esql.create_new_balasts(ENGINE, batch_id= batch_num, num_balasts= num_balast)


class InternalKeyRing(dict):
    def __init__(self):
        self.initializing = True
        super().__init__()

    def set_initializing(self, initializing):
        self.initializing = initializing

    def __setitem__(self, key, value):
        # print("Begin key ring set item")
        # print("Key Ring Key: ", key)
        # print("Key Ring Value: ", value)
        if not self.initializing:
            if key == "Arm&Clamp":
                esql.update_key_ring(ENGINE, "Gripper", None, value)
                esql.update_key_ring(ENGINE, "Clamp", None, value)
            else:
                esql.update_key_ring(ENGINE, key, None, value)
        # print("Done key ring set item")
        return super().__setitem__(key, value)


class UnitOpsLocIndexer(_LocIndexer):
    def __setitem__(self, key, value):
        # print("In loc indexer: ")
        # print(key)
        # print(value)
        if key[1] == 'Status':
            # The UnitOpsDataFrame is 0 indexed while the TaskSchedule table is 1 indexed, 
            # so add 1 to get the correct index.
            esql.append_task_status_update(ENGINE, key[0] + 1, value)
        else:
            print("Loc call with different key: ", key[1])
        super().__setitem__(key, value)

class UnitOpsDataFrame(pd.DataFrame):
    def __init__(self, data=None, index=None, columns=None, dtype=None, copy=None):
        # self.initializing = True
        super().__init__(data= data, index= index, columns= columns, dtype= dtype, copy= copy)

    def __setitem__(self, idx, value):
        # print("Woo")
        # print("Index: ", idx)
        # print("Value: ", value)
        return super().__setitem__(idx, value)

    @property
    def loc(self):
        return UnitOpsLocIndexer("loc", self)

def main():
    # dictionary = {}
    # internal_dict = InternalFluidDict()
    # internal_dict["Volume (mL)"] = 120.0
    # dictionary["Cu Solution"] = internal_dict
    # dictionary["Cu Solution"]["Volume (mL)"] = 123
    # print("Volume: ", dictionary["Cu Solution"]["Volume (mL)"])
    # print(dictionary)
    # header = ["Sample Name", "UnitOP", "Duration (Ds)", "Reactor", "Reactor Temperature (C)", "Batch Number"]
    # dataframe = UnitOpsDataFrame(columns= header)
    # # dataframe = test_df()
    # dataframe["Sample Name"] = ["Work", "Or something"]
    # print(dataframe)
    # dataframe.loc[1, "Status"] = "New Test Status"
    # print(dataframe)
    # print("Dataframe dtype: ", type(dataframe))
    # sub_df = UnitOpsDataFrame([["ABCD", "add_fluids", 2*6, None, 0, 0]], columns = header)
    # unit_ops_df = pd.concat([dataframe, sub_df])
    # unit_ops_df = UnitOpsDataFrame(unit_ops_df)
    # print("Dataframe dtype after concat: ", type(unit_ops_df))
    # print(unit_ops_df)

    # system_db = SystemDict()
    # internal = InternalKeyRing()
    # internal["A"] = "B"
    # system_db["Test Internal Dict"] = internal
    # system_db["Test Internal Dict"]["A"] = "C"

    # pipette_array = np.arange(0,48).reshape(-1,3)
    # print("Pipette array type: ", type(pipette_array))
    # test_array = InternalVialRack(pipette_array.shape, side= "right")
    # test_array[1][1] = "ABC"
    # test_array[0][0] = "Empty"

    # # print(test_array)

    # func_generated_array = create_internal_vial_rack(loaded_rack_left, "left")
    # print("Left rack: ", func_generated_array)

    # func_generated_array = create_internal_vial_rack(loaded_rack_right, "right")
    # print("Right rack: ", func_generated_array)

    test_array = np.array([[True, False, False], [False, False, True]])
    for elem in np.argwhere(test_array):
        print("Row: ", elem[0])
        print("Col: ", elem[1])

    for row in test_array:
        print(row)
        print(type(row))
        print(type(row) == np.ndarray)

if __name__ == "__main__":
    main()