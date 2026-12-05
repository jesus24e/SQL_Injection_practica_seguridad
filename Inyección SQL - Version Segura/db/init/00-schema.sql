CREATE DATABASE IF NOT EXISTS registros CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE registros;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL,
  CONSTRAINT uq_users_username UNIQUE (username)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS registros (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL,
  email VARCHAR(100),
  telefono VARCHAR(20),
  notas VARCHAR(255),
  INDEX idx_registros_nombre (nombre),
  INDEX idx_registros_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS facturas (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cliente VARCHAR(100),
  rfc VARCHAR(20),
  monto DECIMAL(10,2)
) ENGINE=InnoDB;

-- Hashes scrypt (N=32768, r=8, p=3), cada uno con sal aleatoria.
-- Credenciales didácticas documentadas en el README; cambiar antes de cualquier uso real.
INSERT IGNORE INTO users (username, password_hash, role) VALUES
('admin', 'scrypt$32768$8$3$07ada0d517acee5c4063761513f80bae$01d599319a0147ff48df6ee86336c88c23011adc8d080fad9c5a57715e0b890b90c4917a448c051d2deae5e0294d13d9012c9b79c32e6851082ad3d6059229ee', 'admin'),
('maria', 'scrypt$32768$8$3$f0bbb7a76c1b3bdc12e33be534977835$53edc3d8a2aace9e8b61a6f342af722a111325d5548bbe6a89c58487dfd7e65a70d5dc853c50a9965b53c7f140ed82a33bbdba06987817bfde860abb6407efae', 'user'),
('carlos', 'scrypt$32768$8$3$6e38f068415628547feb9313124db8bc$a04c6bceb9ad4fdaaa459952d64fc8ada04d8e2af85f1722288697b05d84f56bdcfcf001fbabe2e9f0133c3c6cdf2dea1fe1d10309fa9b846bd88c3e742858e6', 'user');

INSERT IGNORE INTO facturas (id, cliente, rfc, monto) VALUES
(1, 'Ana López', 'ABCD000101XY1', 12500.00),
(2, 'Luis Pérez', 'EFGH000202XY2', 8300.50),
(3, 'Sofía Ramos', 'IJKL000303XY3', 15720.00);
