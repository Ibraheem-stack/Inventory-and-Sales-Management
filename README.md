# Inventory and Sales Management System

A web-based Inventory and Sales Management System developed to simplify product management, sales billing, inventory tracking, and customer credit management.

## Project Information

**Project Name:** Inventory and Sales Management

**Developed By:**

| Student Name | Roll Number |
|---|---|
| Muhammad Ibraheem | 271052566 |
| Muhammad Humayun Khan | 271048919 |

## Technologies Used

### Frontend
- React.js
- JavaScript
- HTML5
- CSS3
- Vite

### Backend
- Python
- Django
- Django REST Framework
- SQLite

## Main Features

### 1. Inventory Management
- Add and manage products.
- View available stock.
- Track product quantities.
- Manage product information and pricing.

### 2. Sales Management
- Create customer bills and invoices.
- Generate sales records.
- View sales history.
- Search sales by customer information.
- Delete sales with appropriate record handling.

### 3. Customer Management
- Manage customer information.
- Store customer names and contact details.
- Access customer records.

### 4. Credit Khata Management
- Maintain customer outstanding balances.
- Record credit transactions.
- Manage partial payments.
- Track customer payment history.
- View remaining customer balances.

### 5. Payment Management
- Support full cash payments.
- Support partial payments.
- Support credit (Udhaar) transactions.
- Maintain payment records.

## Project Structure

```text
InventorySalesManagement/
│
├── backend/
│   ├── accounts/
│   ├── config/
│   ├── customers/
│   ├── inventory/
│   ├── sales/
│   ├── manage.py
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites
- Python
- Node.js and npm
- Git

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd InventorySalesManagement
```

### Step 2: Setup Backend

```bash
cd backend
python -m venv venv
```

Activate