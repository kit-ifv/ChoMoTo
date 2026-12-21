<div align="center">
  <img src="assets/ChomotoIcon.svg" width="160" height="160" style="display: block; margin: 0 auto"/>
</div>

<h1 align="center">ChoMoTo</h1>

<h2 align="center">Build. Estimate. Compare. Automate.</h2>

<p align="center">
  <strong>Discrete Choice Modelling made radically simpler.</strong>
</p>

<p align="left">
  Stop spending <strong>days writing and debugging R scripts</strong> just to test another model specification.
  Build <strong>MNL, Nested Logit, and Cross-Nested Logit</strong> models through an intuitive visual workflow,
  generate complete <strong>Apollo R scripts automatically</strong>, and execute your models with a few clicks.
</p>

<p align="left">
  And when you don't want to build the models yourself, let <strong>Automation</strong> do the work.
</p>

<p align="left">
  Feed it your dataset and let it <strong>systematically explore promising model specifications, estimate and compare them,
  and identify a high-performing model for your data</strong> — potentially turning
  <strong>days of manual model development into just a few hours of automated computation.</strong>
</p>

<p align="center">
  <strong>Your data. Your models. Your choice.</strong>
</p>

<p align="center">
  <em>You focus on the science. We take care of the modelling.</em>
</p>

# 📚 Table of Contents
### 🚀 Getting Started
- [Prerequisites](#prerequisites)
- [Installation](#installation)

### ⚙️ Functionality
- [Usage](#usage)
- [Functionality](#functionality)
- [Manual Workflow](#manual-workflow)
- [Automatic Workflow](#automatic-workflow)

### 📎 Additionals
- [Technical Documentation](#technical-documentation)

# Prerequisites

Before installing the application, make sure the following software is installed and added to your system `PATH`.

### 🐍 Python
- **Python 3.14.2** installed and added to `PATH`
  - Verify the installation: `python --version` to make sure

### 📦 Poetry
- **Poetry** installed and added to PATH
  - poetry --version to make sure
### 📊 R & Apollo
- **R 4.5.2** installed and added to PATH
  - R packages required:
    - `apollo` and `readxl`
      - **Manually:** Open R and run `install.packages("apollo")` and `install.packages("readxl")`.
      - **Automatically:** The application must be started as Administrator to allow automatic installation of the required packages during the first model calculation.

# Installation

### Standard Setup (Windows/macOS/Linux)

1. **Clone the repository**
```bash
   git clone https://github.com/ratuschnypiotr/ChoMoTo
```

2. **Navigate to the project `src` directory**
```bash
   cd <src directory path>
```

3. **Install dependencies**
```bash
   poetry install
```

4. **Activate the virtual environment**
```bash
   poetry env activate
```

5. **Start the application**
```bash
   poetry run python main.py
```

# Usage

When you open ChoMoTo, you'll be greeted by a start screen where you can either:

- **Create a new project** using your own data file (`csv` or `excel`), or
- **Open an existing project** to continue where you left off

### Getting Started

Building a working choice model is straightforward — just follow the application workflow. Each page includes a built-in description to guide you through that step.

### Along the Way

- 🔧 **Global settings** can be changed at any time during your project
- 💾 **Save & close** whenever you like — your progress is preserved, so you can pick up right where you left off

<em>Have fun!</em> 🎉

# Functionality

The application automatically generates R scripts from a predefined configuration and uses the **Apollo package** to estimate discrete choice models. Instead of manually writing and maintaining complex R scripts, users can configure, estimate, and compare models through an intuitive graphical interface.

The goal is to simplify the modeling workflow, reduce coding errors, and make advanced model configuration accessible without requiring users to write hundreds of lines of R code.

## Key Features

### Model Configuration
- **Flexible parameter configuration:** Quickly adjust model parameters through an intuitive interface.
- **Interaction effects:** Define interaction effects based on domain knowledge and modeling assumptions.
- **Complex nest structures:** Build and customize nested model structures using a user-friendly drag-and-drop graph editor.
- **Automated optimization:** Automatically search for optimal parameter configurations for your dataset.

### Model Estimation and Comparison
- **Automated R script generation:** Generate the R code required to estimate models without writing scripts manually.
- **Structured model outputs:** View estimation results in a clear, organized, and easy-to-understand format.
- **Customizable visualizations:** Configure color scales to suit your preferences and make results easier to interpret.
- **Model comparison:** Estimate and compare multiple models using the same dataset to evaluate different specifications.

### Accessibility and Usability
- **Cross-device accessibility:** Access your project and continue working across different devices.
- **Reduced coding errors:** Minimize common scripting mistakes through predefined configurations and automated code generation.
- **Workflow-driven modeling:** Follow a guided workflow instead of manually writing and maintaining hundreds of lines of R code.

## Our Goal

We want to make complex model specification and estimation simpler, more transparent, and more enjoyable. By combining an intuitive graphical interface with the flexibility of R and the Apollo package, the application allows users to focus on their modeling assumptions and results rather than the technical details of writing code.

# Manual Workflow

You create a new project by setting its name and uploading your data file. You'll then be taken automatically to the first workflow step. Progress through the workflow by clicking the **"Next"** button, or jump between steps using the navigation bar on the left side.

### Step 1: Data Parsing

Check whether your data has been parsed correctly from your file. You'll see the first few rows of your dataset, along with the total number of rows and columns.

If your data hasn't been parsed correctly, try changing the data separator. If that doesn't help, your data likely isn't in the right format — see [Data Formatter](#data-formatter).

### Step 2: Datatypes

Set the datatypes for your dataset's columns. Datatypes are detected automatically, but you can always change them manually. You can also ignore columns you don't want considered in your choice model. For numeric columns, you'll see their value range.

> **To progress:** choose a **choice column** and a **PersonID column**.

### Step 3: Alternatives

Choose the reference alternative for your choice column, set aliases, and select availability columns. You can also assign alternative-specific columns to their respective alternatives.

> **To progress:** choose a **reference alternative**.

### Step 4: Nesting

Manually create the nest structure for your choice model using our intuitive drag-and-drop nest editor. Once you're done, click **"Validate Graph"** to verify your nest structure and automatically set its type. A standard MNL structure is set by default.

> ⚠️ **Important:** Don't forget to validate your graph before clicking "Next" — otherwise your changes won't be saved.

### Step 5: Labels

This step is optional and does not affect the result script. Labels let you group influence factors so you can sort and find them more easily later.

### Step 6: References

Choose a reference value for every categorical influence factor. The "Easy Select" button automatically picks the last value of each factor as its reference.

> **To progress:** Choose a **reference characteristic** for all factors.

### Step 7: Influence Factors

This step is the core of script creation. Here you choose which influence factors to include in the result script. You can switch between the label view (where all factors within a label are grouped together) and the basic view. To assign an influence factor to an alternative, click the checkbox between them.

### Step 8: Interaction Effects

Here you can define interaction effects between parameters:

1. Select both parameters.
2. Select the alternatives for which the interaction should be enabled.
3. Click "Create Interaction".

The interactions you create appear directly below, where you can also delete them.

### Step 9: Verification

This step gives you an overview of all parameters and interaction effects that will be estimated in the next step. Check that everything looks correct, and your model is ready.

### Step 10: Execution

In this step, your Discrete Choice Model is executed and evaluated. Simply click "Start Execution".

> **To progress:** Execute your script, then click "Show Results".

### Step 11: Results

Here you can view the detailed results of your executed models. All parameters are evaluated, and their results are shown in a table. In the settings, you can define color scales for each result type.

If the model isn't what you wanted, or you simply want to try something different, click "New choice model" and adjust the parameters again. Once you have executed multiple models in a project, you can compare them in **comparison mode**, which shows the most important results of all models in the project in the table below. Use the "Undo" button to return to the model whose results you prefer.

> ⚠️ **Important:** "Undo" deletes all models created after the selected one, so the selected model becomes the last one in the project.

# Automatic Workflow

To estimate the best model configuration automatically, complete manual steps 1–6 and then click "Auto-DCM".

1. Choose the metric the model should be optimized for.
2. Adjust the correlation threshold.
3. Click "Start calculation" and wait.

While the calculation runs, the best parameters found in each iteration are displayed below. Depending on the number of parameters in your project, this may take some time. To speed it up, you can increase the number of cores used for the calculation in the settings.

When the calculation finishes, you can open the results. They show the models from every iteration, as well as the estimated best final model.

# Technical Documentation

Below you'll find the technical documentation covering the main project structure. 
> ⚠️ **Note:** This documentation is not yet complete — it currently covers only the first version of the application. The first document (Requirements Specification) is only available in german.

### 📋 Requirements Specification
- 📄 [Requirements Specification v1.0](./docs/requirements.pdf)

### ✏️ Draft Document
- 📄 [Draft Document v1.0](./docs/draft.pdf)

### 🛠️ Implementation Documentation
- 📄 [Implementation Documentation v1.0](./docs/implementation.pdf)

### ✅ Quality Assurance Documentation
- 📄 [Quality Assurance v1.0](./docs/testing.pdf)
