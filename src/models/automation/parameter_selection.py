import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import log_loss
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler

from src.models.data.betaparameters.beta_parameter import BetaParameter
from src.models.data.column.column_data import ColumnData
from src.models.data.column.column_type import ColumnType
from src.models.data.parser.csv_parser import CSVParser
from src.models.data.parser.parser_config import CSVParserConfig


def preselect_parameters(
    survey_data_path: Path,
    columns: ColumnData,
    candidate_parameters: list[BetaParameter],
    logger: logging.Logger,
) -> list[BetaParameter]:
    """
    This function is responsible for filtering candidate parameters using different filtering methods. The automatic
    estimator only has to call this function, while changes to the methods can be made here.
    :param survey_data_path: The path to the survey data file.
    :param columns: The columns of the survey data file.
    :param candidate_parameters: The candidate parameters to filter.
    :param logger: The logger to use.
    :return: The preselected parameters.
    """

    selected_parameters = _remove_na_parameters(candidate_parameters)

    selected_parameters = _filter_near_zero_variance(
        survey_data_path=survey_data_path,
        columns=columns,
        candidate_parameters=selected_parameters,
        logger=logger,
        min_representation_ratio=0.01,
    )

    selected_parameters = _filter_parameters_with_forest(
        survey_data_path=survey_data_path,
        columns=columns,
        candidate_parameters=selected_parameters,
        logger=logger,
        # importance_threshold=0.0005,
    )

    return selected_parameters


def _filter_near_zero_variance(
    survey_data_path: Path,
    columns: ColumnData,
    candidate_parameters: list[BetaParameter],
    logger: logging.Logger,
    min_representation_ratio: float = 0.01,
) -> list[BetaParameter]:
    """
    Drops candidate parameters whose underlying feature values have near-zero variance
    or occur in less than `min_representation_ratio` of the total sample.
    Prevents numerical instability and extreme beta estimates during optimization.

    [SCIENTIFIC FOUNDATION: Variance Thresholding]
    Removes candidate parameters exhibiting near-zero variance or sparse representation (< 1%).
    In Maximum Likelihood Estimation (MLE) for discrete choice models, features with virtually
    no dispersion cause near-singular Hessian matrices, leading to numerical instability,
    failure of convergence, and inflated standard errors (Train, 2009).
    """
    parser = CSVParser(CSVParserConfig(path=survey_data_path, separator=","))
    df = parser.data_frame

    cat_columns = columns.get_columns_by_type(ColumnType.CATEGORICAL)
    cat_column_names = [col.column_strategy.name for col in cat_columns]
    df_encoded = pd.get_dummies(df, columns=[name for name in cat_column_names if name in df.columns])

    total_samples = len(df)
    passed_parameters = []
    dropped_count = 0

    for parameter in candidate_parameters:
        target_name = (
            f"{parameter.column_name}_{parameter.name}" if parameter.name is not None else parameter.column_name
        )

        if target_name in df_encoded.columns:
            # Calculate non-zero / positive representation
            active_count = (df_encoded[target_name] != 0).sum()
            ratio = active_count / total_samples

            if ratio >= min_representation_ratio:
                passed_parameters.append(parameter)
            else:
                dropped_count += 1
                logger.info(
                    f"NZV Filter Dropped: {target_name} (Representation: {ratio:.2%} < {min_representation_ratio:.2%})"
                )
        else:
            target_series = df_encoded[target_name].dropna()
            unique_vals = target_series.unique()
            is_binary = set(unique_vals).issubset({0, 1, 0.0, 1.0}) and len(unique_vals) <= 2
            if is_binary:
                active_count = (target_series != 0).sum()
                ratio = active_count / total_samples

                if ratio >= min_representation_ratio:
                    passed_parameters.append(parameter)
                else:
                    dropped_count += 1
                    logger.info(
                        f"NZV Filter Dropped (Binary/Sparse): {target_name} (Representation: {ratio:.2%} < {min_representation_ratio:.2%})"
                    )
            else:
                # Check if a continuous column has zero variance (all values are identical)
                if target_series.nunique() <= 1:
                    dropped_count += 1
                    logger.info(f"NZV Filter Dropped (Zero-Variance Continuous): {target_name}")
                else:
                    passed_parameters.append(parameter)
            passed_parameters.append(parameter)

    logger.info(f"NZV Pre-Filter Complete. Kept {len(passed_parameters)} parameters. Dropped {dropped_count}.")
    return passed_parameters


def _filter_parameters_with_forest(
    survey_data_path: Path,
    columns: ColumnData,
    candidate_parameters: list[BetaParameter],
    logger: logging.Logger,
    n_repeats: int = 20,
    n_std: float = 0.75,
    val_size: float = 0.25,
    random_state: int = 42,
) -> list[BetaParameter]:
    """
    Screens candidate parameters with a Random Forest before the MNL search.

    A variable (all dummy levels of one original column are permuted jointly) is
    kept if shuffling it on held-out data increases the log loss by more than
    `n_std` standard deviations across `n_repeats` permutations, i.e. if its
    permutation importance is distinguishable from zero.
    """
    parser = CSVParser(CSVParserConfig(path=survey_data_path, separator=","))
    df = parser.data_frame

    choice_col = columns.get_choice_column()
    y = df[choice_col.name]

    cat_columns = columns.get_columns_by_type(ColumnType.CATEGORICAL)
    cat_column_names = [col.column_strategy.name for col in cat_columns]
    if choice_col.name not in cat_column_names:
        cat_column_names.append(choice_col.name)
    df_encoded = pd.get_dummies(df, columns=[name for name in cat_column_names if name in df.columns])

    X_dict = {}

    # availability columns are model context only, they are not screened
    for col in columns.get_columns_by_type(ColumnType.AVAILABILITY):
        avail_name = col.column_strategy.name
        if avail_name in df_encoded.columns:
            X_dict[avail_name] = df_encoded[avail_name]

    # group dummy columns by their original variable
    groups: dict[str, list[str]] = {}
    params_by_group: dict[str, list[BetaParameter]] = {}
    for parameter in candidate_parameters:
        if parameter.name is not None:
            target_name = f"{parameter.column_name}_{parameter.name}"
        else:
            target_name = parameter.column_name

        if target_name in df_encoded.columns:
            X_dict[target_name] = df_encoded[target_name]
            groups.setdefault(parameter.column_name, [])
            if target_name not in groups[parameter.column_name]:
                groups[parameter.column_name].append(target_name)
            params_by_group.setdefault(parameter.column_name, []).append(parameter)

    X = pd.DataFrame(X_dict).astype(float)

    # held-out split, so importance is not rewarded for overfitting
    try:
        X_tr, X_val, y_tr, y_val = train_test_split(
            X, y, test_size=val_size, stratify=y
        )  # , random_state=random_state)
    except ValueError:  # rare classes make stratification impossible
        X_tr, X_val, y_tr, y_val = train_test_split(X, y, test_size=val_size)  # , random_state=random_state)

    forest = RandomForestClassifier(n_estimators=100, max_depth=10, n_jobs=-1)  # random_state=random_state, n_jobs=-1)
    forest.fit(X_tr, y_tr)
    classes = forest.classes_

    # log loss matches the likelihood-based MNL objective better than accuracy
    baseline = log_loss(y_val, forest.predict_proba(X_val), labels=classes)

    rng = np.random.default_rng()  # random_state)
    passed_parameters: list[BetaParameter] = []

    for variable, cols in groups.items():
        drops = []
        block = X_val[cols].to_numpy()
        for _ in range(n_repeats):
            X_perm = X_val.copy()
            # permute all dummy columns of the variable jointly (same row order)
            X_perm[cols] = block[rng.permutation(len(X_val))]
            loss = log_loss(y_val, forest.predict_proba(X_perm), labels=classes)
            drops.append(loss - baseline)

        mean, std = float(np.mean(drops)), float(np.std(drops))

        if mean - n_std * std > 0:
            passed_parameters.extend(params_by_group[variable])
        else:
            logger.info(f"Forest Filtered Out: {variable} " f"(Permutation importance: {mean:.6f} ± {std:.6f})")

    return passed_parameters


def _remove_na_parameters(candidate_parameters: list[BetaParameter]) -> list[BetaParameter]:
    parameters = []
    for parameter in candidate_parameters:
        if (parameter.name and "-" not in parameter.name) or not parameter.name:
            parameters.append(parameter)
        else:
            print(parameter.column_name + "_" + parameter.name if parameter.name else parameter.column_name)
    return parameters


def calculate_correlations(survey_data_path: Path, columns: ColumnData) -> pd.DataFrame:
    """
    This method calculates the correlation matrix of all the beta parameters except the ones
    that are set as references
    :param columns: The columns of the survey data
    :param survey_data_path: The path to the survey data
    :return: A pandas DataFrame containing the correlation matrix
    """
    parser = CSVParser(CSVParserConfig(path=survey_data_path, separator=","))

    # ensure that each characteristic has its own column and therefore correlation to the others
    cat_columns = columns.get_columns_by_type(ColumnType.CATEGORICAL)
    cat_column_names = [column.column_strategy.name for column in cat_columns]
    cat_column_names.append(columns.get_choice_column().name)  # treat choice column as categorical

    parameters = pd.get_dummies(parser.data_frame, columns=cat_column_names)
    parameters = parameters.drop(columns=_get_params_to_drop(columns), errors="ignore")

    # columns with more than 20% NaN values are dropped, as they are not reliable for correlation analysis
    nan_threshold = 0.2
    cols_before = parameters.shape[1]
    parameters = parameters.loc[:, parameters.isna().mean() <= nan_threshold]
    print(f"Columns drop because of to much NaN: {cols_before - parameters.shape[1]}")

    # Columns with NaN values are dropped
    rows_before = parameters.shape[0]
    parameters = parameters.dropna()
    print(f"Rows dropped because of NaN: {rows_before - parameters.shape[0]} of {rows_before}")

    # should columns with one unique value be dropped?
    parameters = parameters.loc[:, parameters.nunique(dropna=True) > 1]

    return parameters.corr(numeric_only=True)


def _get_params_to_drop(columns: ColumnData) -> list[str]:
    params_to_drop = []
    params_to_drop.append(
        columns.get_columns_by_type(ColumnType.PERSON_ID)[0].column_strategy.name
    )  # drop the person-id column
    params_to_drop.append(
        columns.get_choice_column().name + "_" + columns.get_choice_column().reference.name
    )  # drop the choice reference
    for column in columns.get_columns_by_type(ColumnType.CATEGORICAL):
        params_to_drop.append(
            column.column_strategy.name + "_" + column.column_strategy.as_categorical().reference.name
        )  # drop the reference characteristics
    for column in columns.get_columns_by_type(ColumnType.AVAILABILITY):
        params_to_drop.append(column.column_strategy.name)  # drop availability columns
    return params_to_drop


def get_correlated_groups(corr_matrix: pd.DataFrame, threshold: float) -> pd.Series:
    valid_cols = corr_matrix.columns[~corr_matrix.isna().any()]
    dropped = set(corr_matrix.columns) - set(valid_cols)
    if dropped:
        print(f"warning: columns with NaN-correlation are ignored: {dropped}")
    corr_matrix = corr_matrix.loc[valid_cols, valid_cols]

    dissimilarity = (1 - np.abs(corr_matrix)).clip(lower=0.0, upper=1.0)

    # base source column name = everything before the last underscore-separated dummy suffix
    base_names = pd.Series(corr_matrix.columns, index=corr_matrix.columns).apply(
        lambda c: c.rsplit("_", 1)[0] if "_" in c else c
    )
    same_source = base_names.values[:, None] == base_names.values[None, :]
    # force max dissimilarity (never merge) for same-source pairs, except the diagonal
    dissimilarity = dissimilarity.mask(same_source & ~np.eye(len(corr_matrix), dtype=bool), 1.0)

    condensed_dist = squareform(
        dissimilarity, checks=False
    )  # Convert to a condensed distance matrix (required by scipy)
    linkage_matrix = linkage(condensed_dist, method="complete")  # Perform hierarchical clustering
    labels = fcluster(linkage_matrix, 1 - threshold, criterion="distance")  # Form clusters
    cluster_groups = pd.Series(labels, index=corr_matrix.columns)  # Map the parameters to their clusters
    return cluster_groups


def get_group(parameter: BetaParameter, parameter_groups: pd.Series) -> set[int]:
    """
    Returns the correlation group ID for a parameter, or None if not found.

    parameter_groups is indexed by dummy-expanded column names (e.g. 'income_high'),
    while parameter.column_name is the base name (e.g. 'income'). We match by prefix.
    """
    if parameter.name is not None:
        target_name = f"{parameter.column_name}_{parameter.name}"
    else:
        target_name = parameter.column_name

    exact_mask = parameter_groups.index == target_name
    matches = parameter_groups[exact_mask]

    return set(int(g) for g in matches.unique())
