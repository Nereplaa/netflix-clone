# Netflix Clone

A full-stack web application designed to replicate the core features and user experience of a modern streaming platform. The project features a robust backend architecture, a comprehensive administrative dashboard for content management, and a sleek, responsive frontend.

## Features

- **User Authentication:** Secure registration, login, and session management system.
- **Sleek UI/UX:** A visually appealing, responsive dark-mode interface inspired by modern streaming platforms.
- **Content Browsing:** Dynamic content discovery, categorization by genres, and detailed view pages.
- **Admin Dashboard:** A dedicated administrative interface to efficiently add, edit, and remove content (movies, series, animations) and manage user accounts.
- **Video Player Integration:** Built-in support for video playback functionality.

## Technologies Used

- **Backend:** Python 3, Flask, Werkzeug
- **Database:** MySQL (using `mysql-connector-python`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Architecture:** Blueprint-based modular routing for clean and scalable codebase.

## Quick Start

### Prerequisites
Make sure you have Python 3 and a running MySQL instance on your system.

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Nereplaa/netflix-clone.git
   cd netflix-clone
   ```

2. Install the required dependencies:
   ```bash
   pip install flask mysql-connector-python werkzeug
   ```
   *(Alternatively, use `pip install -r requirements.txt` if available)*

3. Setup the database and initialize the application:
   ```bash
   python setup.py
   ```
   *This script automatically creates the necessary database, tables, and populates the system with initial sample data and an admin account.*

4. Run the development server:
   ```bash
   python app.py
   ```
   *The application will now be accessible at `http://localhost:5000`*

## Default Credentials
- **Admin Account:** `admin@netflix.com` / `Admin123`
- **User Account:** You can easily register a new user through the application's interface.

## Lisans ve Atıf

Copyright (c) 2026 Alperen Yağmur. **Tüm hakları saklıdır.**

Bu proje açık kaynak değildir. Yazılı izin olmadan kullanılamaz, kopyalanamaz, değiştirilemez, dağıtılamaz veya ticari amaçla kullanılamaz. Ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

İzin için [GitHub üzerinden](https://github.com/Nereplaa) iletişime geçin. Atıf: Alperen Yağmur, *netflix-clone*, https://github.com/Nereplaa/netflix-clone
