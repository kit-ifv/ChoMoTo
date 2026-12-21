from pathlib import Path

from pydantic import BaseModel

from src.models.data.column.column_data import ColumnData, ColumnDataModel
from src.models.data.label import Label
from src.models.data.result.model_result import ModelResult
from src.models.data.services.column_services import ColumnService
from src.models.nesting.nest_structure_saving import NestStructureMapper, NestStructureModel
from src.models.project.choice_model import ChoiceModel


class ChoiceModelModel(BaseModel):
    name: str
    description: str
    survey_data_path: Path
    separator: str | None = None
    model_result: ModelResult | None = None
    column_data: ColumnDataModel
    labels: list[Label]
    nest_structure: NestStructureModel | None = None


class ChoiceModelMapper:

    @staticmethod
    def to_model(choice_model: ChoiceModel) -> ChoiceModelModel:
        data = choice_model.column_data
        data_model = None
        if data is not None:
            data_model = data.to_model()
        labels: list[Label] = choice_model.column_services.column_assigner.labels

        return ChoiceModelModel(
            name=choice_model.name,
            description=choice_model.description,
            survey_data_path=choice_model.survey_data_path,
            separator=choice_model.separator,
            model_result=choice_model.model_result,
            column_data=data_model,
            labels=labels,
            nest_structure=NestStructureMapper.to_model(nest_structure=choice_model.nest_structure),
        )

    @staticmethod
    def from_model(model: ChoiceModelModel) -> ChoiceModel:
        data: ColumnData = ColumnData.from_model(
            columns=model.column_data.columns, row_count=model.column_data.row_count
        )
        labels: list[Label] = [Label.model_validate(label) for label in model.labels]
        choice_model: ChoiceModel = ChoiceModel(
            name=model.name,
            description=model.description,
            survey_data_path=model.survey_data_path,
            separator=model.separator,
            model_result=model.model_result,
            column_services=ColumnService(data),
            column_data=data,
            nest_structure=NestStructureMapper.from_model(model.nest_structure),
        )
        choice_model.column_services.column_assigner.labels = labels
        return choice_model

    @staticmethod
    def _get_label_from_name(name: str, labels: list[Label]) -> Label | None:
        for label in labels:
            if label.name == name:
                return label
        return None
