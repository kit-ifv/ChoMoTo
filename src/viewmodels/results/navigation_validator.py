class ResultNavigationValidator:
    """Checks whether the results page may be opened."""

    ERROR_INVALID_PROJECT = "Error while loading project."
    ERROR_MISSING_NAME = "Project name must be set."
    ERROR_MISSING_DATA = "No data was loaded."
    ERROR_NO_PERSON_ID = "Person ID column must be selected."
    ERROR_NO_CHOICE = "Choice column must be selected."
    ERROR_NO_REFERENCE = "A reference alternative must be selected."
    ERROR_NOT_ALL_REFERENCES = "A reference must be selected for each category."
    ERROR_NO_RESULTS_AVAILABLE = "No results available. Start an execution first."

    def validate(self, current_project, loaded_project, column_data) -> str | None:
        """Returns the first error message, or None if navigation is allowed."""
        if current_project is None or current_project is not loaded_project:
            return self.ERROR_INVALID_PROJECT
        if current_project.name is None:
            return self.ERROR_MISSING_NAME
        if column_data is None:
            return self.ERROR_MISSING_DATA
        if column_data.get_person_id_column() is None:
            return self.ERROR_NO_PERSON_ID
        choice_column = column_data.get_choice_column()
        if choice_column is None:
            return self.ERROR_NO_CHOICE
        if choice_column.reference is None:
            return self.ERROR_NO_REFERENCE
        if not column_data.all_references_selected():
            return self.ERROR_NOT_ALL_REFERENCES
        if not any(model.model_result is not None for model in current_project.choice_models):
            return self.ERROR_NO_RESULTS_AVAILABLE
        return None
