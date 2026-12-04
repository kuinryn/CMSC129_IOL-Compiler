# CMSC129_IOL-Compiler# CMSC129_IOL-Compiler

## IOL Compiler and Integrated Development Environment

A Python-based compiler and Integrated Development Environment (IDE) for the **Integer-Oriented Language (IOL)**, developed as a group programming project for CMSC 129.

The application allows users to write, tokenize, compile, and execute IOL programs through a graphical interface. It demonstrates the major stages of a compiler, from lexical analysis and syntax analysis to static semantic checking and program interpretation.

## Project Overview

The IOL IDE provides a simple environment for developing and running programs written in IOL. It processes source code through different compiler stages to identify tokens, check program structure, validate declarations and data types, and execute valid instructions.

The project integrates the compiler components into a Tkinter-based desktop application, allowing users to interact with the language without manually running each compiler stage.

## Features

- **Code Editor** – Provides an interface for writing and editing IOL source code.
- **Lexical Analysis** – Identifies keywords, identifiers, integer literals, and invalid lexemes.
- **Token Generation** – Converts source code into tokens and generates a `.tkn` file.
- **Syntax Analysis** – Checks whether the source code follows the required IOL grammar.
- **Static Semantic Checking** – Validates variable declarations, usage, and type compatibility.
- **Expression Evaluation** – Supports prefix arithmetic expressions and operations.
- **Program Interpretation** – Executes valid IOL statements and processes user input.
- **Variable Table** – Displays declared variables and their corresponding values.
- **Error Handling** – Reports lexical, syntax, and semantic errors during compilation.

## Technologies Used

- **Programming Language:** Python
- **GUI Framework:** Tkinter
- **Compiler Design:** Lexical Analysis, Recursive-Descent Parsing, Static Semantic Analysis, and Interpretation

## Requirements

- Python 3.x
- Tkinter (usually included with standard Python installations)

## Installation and Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/your-username/CMSC129_IOL-Compiler.git
   ```

2. Navigate to the project directory:

   ```bash
   cd CMSC129_IOL-Compiler
   ```

3. Run the application:

   ```bash
   python iol_ide.py
   ```

## How to Use

1. Launch the IOL IDE.
2. Write or open an IOL source file in the code editor.
3. Select **Show Tokenized Code** or press `F6` to view the generated tokens.
4. Select **Compile Code** or press `F5` to perform lexical, syntax, and semantic analysis.
5. If compilation is successful, select **Execute Code** or press `F7` to run the program.
6. Provide the required inputs when prompted and view the program output and variable values in the IDE.

## Compiler Workflow

The application follows this general processing sequence:

```text
       IOL Source Code
              |
              v
       Lexical Analysis
              |
              v
        Token Generation
              |
              v
       Syntax Analysis
              |
              v
   Static Semantic Checking
              |
              v
        Interpretation
              |
              v
       Program Output
```

Each stage contributes to checking and processing the source program before execution.

## Sample Program

The repository includes `test.iol`, which can be used to demonstrate the application's tokenization, compilation, and execution features.

Open the sample file in the IDE, compile it, and execute it to observe how the interpreter processes input, performs arithmetic operations, and displays the results.

## Project Members

- Dave Laurence A. Dagohoy
- Klaire S. Napolitano
- Quennie Nebria

## Course Information

**Course:** CMSC 129  
**Project:** IOL Compiler and Integrated Development Environment  
**Institution:** University of the Philippines Mindanao

---

*Developed as a course requirement for CMSC 129.*