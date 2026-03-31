import mysql.connector
from werkzeug.security import generate_password_hash

db = mysql.connector.connect(
    host='localhost',
    user='root',
    password='Muguruki254@',
    database='foodorahub'
)
cursor = db.cursor()

hashed_password = generate_password_hash('muguruki254@')

cursor.execute("UPDATE users SET password = %s WHERE email = %s", (hashed_password, 'admin@foodorahub.com'))

if cursor.rowcount == 0:
    cursor.execute("INSERT INTO users (name, email, password, role, is_active) VALUES (%s, %s, %s, %s, %s)", 
                   ('Administrator', 'admin@foodorahub.com', hashed_password, 'ADMIN', 1))

db.commit()

print('='*50)
print('✅ Admin password has been set!')
print('='*50)
print('📧 Email: admin@foodorahub.com')
print('🔑 Password: muguruki254@')
print('='*50)

cursor.close()
db.close()
