"""The result categories shown on the results page."""

ESTIMATES = "Estimates"
OVERVIEW = "Overview"
LIKELIHOOD_RATIO = "Likelihood Ratio"

# Display name -> attribute of the model result. The order here is the display order.
# A new category only needs a new entry.
RESULT_CATEGORIES: dict[str, str] = {
    ESTIMATES: "estimates",
    OVERVIEW: "overview",
    LIKELIHOOD_RATIO: "likelihood_ratio",
}
