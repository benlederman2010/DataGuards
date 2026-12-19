
from file_operations import (
    upload_file,
    download_file,
    rename_file,
    delete_file,
    move_file
)


# 1. העלאת קובץ
file_id = upload_file(
    owner_id=1,
    file_name="test.txt",
    content=b"Hello from my secure vault!",
    folder_path="/לימודים/פייתון/"
)

print("File uploaded successfully!")
print("File ID:", file_id)

# בדיקת חסימת משתמש ללא הרשאה
try:
    download_file(file_id, user_id=2)
    print("ERROR: Unauthorized user was allowed to download!")

except PermissionError:
    print("Unauthorized download blocked successfully!")


# 2. הורדת קובץ
content = download_file(file_id, user_id=1)

print("Downloaded content:", content)


# 3. שינוי שם
result = rename_file(file_id, "my_new_file.txt")

if result:
    print("File renamed successfully!")


# 4. העברת קובץ לתיקייה אחרת
result = move_file(file_id, "/תמונות/חופשה/")

if result:
    print("File moved successfully!")


# 5. מחיקת קובץ
result = delete_file(file_id)

if result:
    print("File deleted successfully!")
