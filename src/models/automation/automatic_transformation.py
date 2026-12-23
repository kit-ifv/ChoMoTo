from src.models.automation.transformation_type import TransformationType
from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.betaparameters.single_beta_parameter import SingleBetaParameter
from src.models.data.betaparameters.beta_parameter_manager import BetaParameterManager
from src.models.data.column.column_type import ColumnType
from src.models.project.choice_model import ChoiceModel


def expand_parameter_pool_with_transformations(
    parameters: list[BetaParameter], choice_model: ChoiceModel
) -> list[BetaParameter]:
    """
    Adds a bete parameter for each available transformation type for each numerical influence factor.
    :param parameters: The initial set of parameters
    :param choice_model: The model choice model that contains the parameters
    :return: The list of bete parameters including the newly created once.
    """
    expanded_pool = []

    for param in parameters:
        current_trans = param.transformation_type

        # Guard: Skip if already transformed
        if current_trans != TransformationType.LINEAR:
            expanded_pool.append(param)
            continue

        base_col_name = param.column_name

        # Iterate through all available transformation types dynamically from the Enum!
        for trans_type in TransformationType:
            if trans_type == TransformationType.LINEAR:
                # Always keep the original linear variant
                param.transformation_type = TransformationType.LINEAR
                expanded_pool.append(param)
            else:
                # Only apply non-linear transformations if the base column is numeric
                if choice_model.column_services.type_handler.is_type(base_col_name, ColumnType.NUMERIC):
                    alias_name = trans_type.alias_func(base_col_name)
                    transformed_param = SingleBetaParameter(
                        column_name=alias_name,
                        is_shared=param.is_shared,
                        specific_alternative=param.specific_alternative,
                    )
                    transformed_param.transformation_type = trans_type
                    transformed_param.name = param.name
                    expanded_pool.append(transformed_param)
                    choice_model.column_services.beta_parameter_proxy.add_parameter(
                        label=BetaParameterManager.DEFAULT_LABEL, parameter=transformed_param
                    )

    return expanded_pool


def get_base_column(column_name: str) -> str:
    """
    Gets the base column name without the transformation pre- or suffix.
    :param column_name: the column name that may includes pre- and suffix
    :return: The stripped column name
    """
    for trans_type in TransformationType:
        if trans_type == TransformationType.LINEAR:
            continue
        base = trans_type.extract_base_func(column_name)
        if base != column_name:
            return base
    return column_name


def generate_dynamic_transformation(parameter: BetaParameter, transform_type: TransformationType):
    """
    Generates all the information necessary to include a given maybe transformed parameter in the model and later in the script.
    :param parameter: The given beta parameter
    :param transform_type: The transformation type of the parameter
    :return:
    A dictionary containing the following transformation metadata:
            - **column_name** (str): The column alias.
            - **formula** (str): The generated formula string for the transformation.
            - **main_param** (str): The primary parameter identifier string.
            - **extra_params** (dict): Additional parameters required by the transformation (if any)
                mapped to their default values.
            - **in_likelihood** (bool): Flag indicating whether the transformation is included in the likelihood.
    """
    col_alias = parameter.column_name

    base_col = transform_type.extract_base_func(col_alias)

    main_param = f"b_{col_alias}"
    extra_params = {}
    param_for_formula = main_param

    if transform_type.requires_params and transform_type.param_func:
        lambda_param = transform_type.param_func(base_col)
        param_for_formula = lambda_param
        extra_params[lambda_param] = transform_type.default_value

    formula_str = transform_type.formula_func(base_col, param_for_formula)

    return {
        "column_name": col_alias,
        "formula": formula_str,
        "main_param": main_param,
        "extra_params": extra_params,
        "in_likelihood": transform_type.in_likelihood,
    }
