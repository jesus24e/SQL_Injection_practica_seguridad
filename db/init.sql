CREATE DATABASE IF NOT EXISTS registros CHARACTER SET utf8mb4;
USE registros;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL,
  password VARCHAR(50) NOT NULL,
  role VARCHAR(20) NOT NULL
);

CREATE TABLE registros (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  email VARCHAR(100),
  telefono VARCHAR(20),
  notas VARCHAR(255)
);

CREATE TABLE facturas (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cliente VARCHAR(100),
  rfc VARCHAR(20),
  monto DECIMAL(10,2)
);

-- Todos los datos son ficticios. Los registros los siembra la aplicación al iniciar.
INSERT INTO users (username, password, role) VALUES
  ('admin', 'admin123', 'admin'),
  ('maria', 'maria2024', 'user'),
  ('carlos', 'carlos456', 'user');

INSERT INTO facturas (cliente, rfc, monto) VALUES
  ('Ana López', 'ABCD000101XY1', 12500.00),
  ('Luis Pérez', 'EFGH000202XY2', 8300.50),
  ('Sofía Ramos', 'IJKL000303XY3', 15720.00);
