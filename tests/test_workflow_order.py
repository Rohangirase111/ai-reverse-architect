from backend.schemas.application import ApplicationModel


def _model(steps):
    return ApplicationModel(
        app_name="Test App",
        workflows=[{"workflow_id": "wf_1", "name": "Main flow", "steps": steps}],
    )


def test_missing_order_is_filled_from_position():
    model = _model([
        {"action": "Open the notebook"},
        {"action": "Run the cells"},
    ])
    orders = [step.order for step in model.workflows[0].steps]
    assert orders == [1, 2]


def test_missing_step_id_is_filled():
    model = _model([{"action": "Open the notebook", "order": 1}])
    assert model.workflows[0].steps[0].step_id == "wf_1_step_1"


def test_given_values_are_kept():
    model = _model([{"step_id": "s_a", "order": 5, "action": "Do it"}])
    step = model.workflows[0].steps[0]
    assert step.step_id == "s_a"
    assert step.order == 5