from pathlib import Path

from src.application.application import Application

app = Application()
app.run()

app.start_view_model.on_new_project("Debug", str(Path("../tests/unit/models/model_computation/test_input_file.csv")))
app.navigation_manager.next_page()
app.datatype_view_model.on_change_datatype(0, "Person ID")
app.datatype_view_model.on_change_datatype(1, "Choice")
app.navigation_manager.next_page()
app.alternatives_view_model.on_set_availability_column("1", "av_ped")
app.alternatives_view_model.on_set_availability_column("2", "av_bike")
app.alternatives_view_model.on_set_availability_column("3", "av_car")
app.alternatives_view_model.on_set_availability_column("4", "av_put")
app.alternatives_view_model.on_set_reference("1")
app.navigation_manager.next_page()
app.navigation_manager.next_page()
app.navigation_manager.next_page()
app.navigation_manager.next_page()
app.navigation_manager.next_page()
# asyncio.run(app.execution_view_model.on_start_execution())
# app.navigation_manager.next_page()

# new iteration
# app.result_view_model.new_iteration()
# app.influence_factor_view_model.on_set_influence_factor("1", "time_walk", True)
# app.navigation_manager.next_page()
# app.navigation_manager.next_page()
