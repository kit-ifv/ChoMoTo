import numpy as np
import pandas as pd
from scipy.stats import boxcox

from .panda_parser import PandaParser
from .parser_config import CSVParserConfig
from .parser_type import ParserType


class CSVParser(PandaParser):
    """This class reads a CSV file and stores its data in a pandas DataFrame.

    This class provides the functionality to read a CSV file from a given file path,
    with a specified column separator. It handles missing files and allows further processing
    of the data through pandas DataFrame.

    :var separator (str): The separator for the CSV file.
    """

    _EMPTY_SPACE_REPLACEMENT = "_"
    _ENCODINGS_TO_TRY = ("utf-8-sig", "utf-8", "cp1252", "latin-1")

    def __init__(self, config: CSVParserConfig):
        """
        Initialize a CSV parser instance with an empty dataframe.
        :param config: The configuration of the parser, containing the path and separator.
        """
        super().__init__(survey_data_path=config.path, data_frame=pd.DataFrame())
        self.separator = config.separator
        self.read()

    def read(self) -> bool:
        try:
            df = self._read_csv_with_fallback_encoding()
            df.columns = self._normalize_headers(df.columns)

            if df.empty:
                self._data_frame = df
                return True

            first_col_name = df.columns[0]
            first_col_data = df[first_col_name]

            is_int = pd.api.types.is_integer_dtype(first_col_data)

            is_sequential = False
            if is_int and not first_col_data.empty:
                start_val = first_col_data.iloc[0]
                expected_sequence = range(start_val, start_val + len(df))
                is_sequential = (first_col_data == expected_sequence).all()

            if is_int and is_sequential:
                self._data_frame = df.set_index(first_col_name, drop=True)
            else:
                self._data_frame = df
            # # 1. Load original LPMC dataset
            # url = "https://transp-or.epfl.ch/data/lpmc.dat"
            # df = pd.read_csv(url, sep="\t")
            #
            # assert len(df) == 81086, f"Expected 81086 rows, got {len(df)}"
            #
            # # 2. Construct unique personID using (household_id, person_n)
            # if "person_n" in df.columns:
            #     df["personID"] = (
            #             df.groupby(["household_id", "person_n"], sort=False).ngroup() + 1
            #     )
            # else:
            #     raise KeyError(
            #         "Column 'person_n' not found in this file; group by ['household_id', 'age', 'female', 'driving_license'] instead.")
            #
            # # Move personID right after household_id
            # cols = df.columns.tolist()
            # cols.remove("personID")
            # cols.insert(cols.index("household_id") + 1, "personID")
            # df = df[cols]
            #
            # # 3. Split into the first two survey years (Training: 54,766) and the third year (OOS: 26,320)
            # train_df = df[df["survey_year"].isin([1, 2])].copy()
            # oos_df = df[df["survey_year"] == 3].copy()
            #
            # assert len(train_df) == 54766, f"Expected 54766 train rows, got {len(train_df)}"
            # assert len(oos_df) == 26320, f"Expected 26320 OOS rows, got {len(oos_df)}"
            #
            # # 4. Save all three datasets as CSV files
            # df.to_csv("lpmc_full_81086.csv", index=False)
            # train_df.to_csv("lpmc_train_years1_2_54766.csv", index=False)
            # oos_df.to_csv("lpmc_oos_year3_26320.csv", index=False)
            #
            # print(f"Total unique persons: {df['personID'].nunique()}")
            return True
        except FileNotFoundError:
            return False

    # used in my little experiments :)
    def _prep_for_swiss_dataset(self):
        engineered_df = self._data_frame.copy()

        for col in self._data_frame.columns:
            # Skip target/choice variable
            if col.upper() in ["CHOICE", "DECISION", "ID", "ORIGIN", "DEST"]:
                continue

            series = self._data_frame[col].dropna()
            num_unique = series.nunique()
            min_val = series.min()

            # Check if the feature is continuous (not binary, not low-cardinality categorical)
            is_binary = set(series.unique()).issubset({0, 1})
            is_continuous = (num_unique > 10) and not is_binary

            if is_continuous:
                # 1. Standard Z-Score Scaling (Fixes scale disparities for MLE)
                # mean, std = series.mean(), series.std()
                # if std > 0:
                #   engineered_df[f"{col}scaled"] = (self._data_frame[col] - mean) / std

                # 2. Selective Log Transformation (Only for non-negative continuous features)
                if min_val > 0:
                    engineered_df[f"ln{col}"] = np.log(self._data_frame[col])
                elif min_val == 0:
                    # Shift by 1 to safely handle zeros: ln(x + 1)
                    engineered_df[f"ln{col}plus1"] = np.log1p(self._data_frame[col])
            engineered_df.to_csv(self.survey_data_path, sep=self.separator, index=False)
        return engineered_df

    def _read_csv_with_fallback_encoding(self) -> pd.DataFrame:
        last_decode_error = None
        for encoding in self._ENCODINGS_TO_TRY:
            try:
                return pd.read_csv(self.survey_data_path, sep=self.separator, encoding=encoding)
            except UnicodeDecodeError as exc:
                last_decode_error = exc

        if last_decode_error is not None:
            raise last_decode_error

        return pd.read_csv(self.survey_data_path, sep=self.separator)

    def get_parser_type(self) -> ParserType:
        return ParserType.PANDA_CSV

    def get_parser_config(self) -> CSVParserConfig:
        return CSVParserConfig(path=self.survey_data_path, separator=self.separator)
