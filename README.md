# Casher System (Dubai Store System)

A comprehensive Point of Sale (POS) and store management system designed for mobile and electronics stores. Built with Python, this desktop application provides a complete solution for managing sales, inventory, shifts, and users, featuring a modern graphical user interface and robust database management.

## Features

The Casher System offers a wide range of features tailored for retail environments:

*   **User Management & Authentication:** Secure login system with role-based access control (Admin and Seller roles).
*   **Inventory Management:** Comprehensive product tracking including serial numbers, categories, purchase/sale prices, stock quantities, and device-specific attributes (storage, battery, repair serials).
*   **Sales & Invoicing:** Efficient point-of-sale interface for processing transactions, handling returns, and generating invoices.
*   **Shift Management:** Track cash drawer balances (opening/closing cash) and total sales per shift.
*   **Barcode Generation:** Built-in capability to generate and print product barcodes.
*   **PDF Reporting:** Generate professional PDF reports and invoices with Arabic text support.
*   **Data Import:** Utility scripts to import product data from CSV files.
*   **Database Optimization:** Automated database initialization, schema updates, and indexing for fast product searches.

## Technology Stack

The application is built using a robust set of Python libraries and tools:

*   **Core Language:** Python 3
*   **GUI Framework:** `tkinter`, `customtkinter` (for modern UI elements)
*   **Database:** SQLite3 (`pos_system.db`)
*   **Data Processing:** `pandas`
*   **PDF Generation:** `reportlab`
*   **Barcode Generation:** `python-barcode`
*   **Image Processing:** `Pillow` (PIL)
*   **Arabic Text Support:** `arabic_reshaper`, `python-bidi`
*   **Printing:** `pywin32` (win32print, win32ui, win32api)
*   **Packaging:** `PyInstaller`

## Project Structure

The repository contains the following key files:

| File | Description |
| :--- | :--- |
| `LoginWindow.py` | The main entry point and core application logic, including UI, database initialization, and sales processing. |
| `build_exe.py` | Script to package the application into a standalone Windows executable using PyInstaller. |
| `LoginWindow.spec` | PyInstaller specification file defining the build configuration, bundled data, and icon. |
| `import_products.py` | Utility script to import product data from a CSV file into the SQLite database. |
| `Indexes.py` | Database maintenance script to create indexes on the products table for optimized searching. |
| `add.py` & `check.py` | Database migration scripts to update the schema with new columns (e.g., storage, battery, prices). |
| `pos_system.db` | The SQLite database file (created automatically upon initialization). |

## Installation and Setup

### Prerequisites

Ensure you have Python 3 installed on your system. You will also need to install the required dependencies.

### Running from Source

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/abdoo462/casher-system.git
    cd casher-system
    ```

2.  **Install dependencies:**
    You can install the necessary packages using pip:
    ```bash
    pip install customtkinter pandas reportlab arabic-reshaper python-bidi python-barcode Pillow pywin32
    ```

3.  **Run the application:**
    ```bash
    python LoginWindow.py
    ```

### Building the Executable (Windows )

To create a standalone `.exe` file for Windows, you can use the provided build script.

1.  Ensure `PyInstaller` is installed:
    ```bash
    pip install pyinstaller
    ```

2.  Run the build script:
    ```bash
    python build_exe.py
    ```
    The executable will be generated in the `dist` folder.

## Default Credentials

Upon initial database creation, the system sets up default users:

*   **Admin:** Username: `wael`, Password: `01222969090`
*   **Seller:** Username: `seller`, Password: `0000`

*Note: It is highly recommended to change these credentials in a production environment.*

## License

This project includes an `OFL.txt` file, which typically refers to the SIL Open Font License, likely applying to the bundled Arabic fonts (Amiri). Please review the repository for specific code licensing details.
