import mysql.connector
from werkzeug.security import generate_password_hash

# Connect to database
db = mysql.connector.connect(
    host='localhost',
    user='root',
    password='Muguruki254@',
    database='foodorahub'
)
cursor = db.cursor()

# New password
new_password = 'muguruki254@'

# Generate hash
hashed_password = generate_password_hash(new_password)

# Update admin password
cursor.execute("""
    UPDATE users 
    SET password = %s 
    WHERE email = 'admin@foodorahub.com' OR role = 'ADMIN'
""", (hashed_password,))

db.commit()

print("="*50)
print("✅ Admin password has been updated!")
print("="*50)
print(f"📧 Email: admin@foodorahub.com")
print(f"🔑 New Password: {new_password}")
print(f"🔒 Hashed: {hashed_password[:50]}...")
print("="*50)
print("\n🚀 Restart your Flask app and login!")

cursor.close()
db.close()