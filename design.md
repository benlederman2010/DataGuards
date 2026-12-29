# CyberVault – תכנון (משימה 1) ופרוטוקול (משימה 2)

> מותאם ל-`models.py` ול-`Protocol.py`. יש לבדוק את מבנה `ProtocolMessage` מול הקוד.

## 1. Use Case Diagram

```mermaid
flowchart LR
    U([User])
    O([File Owner])
    O -. is a .-> U
    U --- R(Register)
    U --- L(Login)
    U --- LO(Logout)
    U --- UP(Upload File)
    U --- DL(Download File)
    U --- MF(List My Files)
    U --- SW(Shared With Me)
    U --- RN(Rename File)
    U --- DE(Delete File)
    O --- GP(View Permissions)
    O --- SH(Share File)
    O --- RV(Revoke Permission)
```

`Download`, `Rename`, `Delete` מותרים לבעלים או למי שקיבל הרשאה מתאימה.

## 2. Class Diagram

```mermaid
classDiagram
    class VaultUser {
        +int id
        +str username
        +str password_hash
        +bool is_active
        +datetime created_at
    }
    class VaultFile {
        +int id
        +int owner_id
        +str original_name
        +str folder_path
        +bytes content
        +int size_bytes
        +datetime uploaded_at
        +datetime updated_at
    }
    class FilePermission {
        +int id
        +int file_id
        +int user_id
        +bool can_view
        +bool can_download
        +bool can_edit
        +bool can_delete
        +datetime granted_at
    }
    VaultUser "1" --> "*" VaultFile : owns
    VaultFile "1" --> "*" FilePermission
    VaultUser "1" --> "*" FilePermission

    ClientHandler --> RequestRouter
    ClientHandler --> SessionManager
    RequestRouter --> AuthService
    RequestRouter --> FileService
    RequestRouter --> PermissionService
    AuthService --> UserRepository
    FileService --> FileRepository
    FileService --> PermissionService
    PermissionService --> PermissionRepository
```

## 3. Sequence Diagrams

### התחברות

```mermaid
sequenceDiagram
    participant G as Gradio
    participant C as NetworkClient
    participant H as ClientHandler
    participant A as AuthService
    participant D as UserRepository
    G->>C: login(username, password)
    C->>H: LOGIN
    H->>A: login(username, password)
    A->>D: get_by_username(username)
    D-->>A: user / None
    alt credentials valid and user active
        A-->>H: user_id
        H->>H: save authenticated_user_id
        H-->>C: success
    else
        A-->>H: InvalidCredentials
        H-->>C: INVALID_CREDENTIALS
    end
    C-->>G: result
```

### העלאת קובץ

```mermaid
sequenceDiagram
    participant C as NetworkClient
    participant H as ClientHandler
    participant F as FileService
    participant D as FileRepository
    C->>H: length + ProtocolMessage + raw bytes
    H->>H: check login and size limit
    alt allowed
        H->>H: read exactly file_size bytes
        H->>F: upload_file(user_id, filename, content, folder_path)
        F->>D: add file
        D-->>F: file_id after commit
        F-->>H: file_id
        H-->>C: success
    else
        H-->>C: error
        H->>H: close connection (body was not read)
    end
```

## 4. ממשקי מחלקות

| מחלקה | פעולה | מחזירה |
|---|---|---|
| UserRepository | `add(session, username, password_hash)` | `VaultUser` |
| UserRepository | `get_by_username(session, username)` | `VaultUser` או `None` |
| AuthService | `register(username, password)` | `user_id` |
| AuthService | `login(username, password)` | `user_id` |
| SessionManager | `login(user_id)`, `logout()` | `None` |
| SessionManager | `require_user()` | `user_id` או שגיאה |
| FileService | `upload_file(actor_user_id, filename, content, folder_path)` | `file_id` |
| FileService | `download_file(actor_user_id, file_id)` | `bytes` |
| FileService | `get_my_files(actor_user_id)` | `list[dict]` |
| FileService | `rename_file(actor_user_id, file_id, new_name)` | `None` |
| FileService | `delete_file(actor_user_id, file_id)` | `None` |
| PermissionService | `get_file_permissions(actor_user_id, file_id)` | `list[dict]` |
| PermissionService | `share_file(actor_user_id, file_id, target_username, permissions)` | `None` |
| PermissionService | `revoke_permission(actor_user_id, file_id, target_username)` | `None` |
| PermissionService | `list_shared_files(actor_user_id)` | `list[dict]` |

`SessionManager` נוצר בנפרד לכל חיבור.

## 5. חלוקת אחריות

| תלמיד | תחום | קבצים |
|---|---|---|
| 1 | אימות זהות | `auth_service.py`, `user_repository.py`, `session_manager.py` |
| 2 | ניהול קבצים | `file_service.py`, `file_repository.py` |
| 3 | הרשאות | `permission_service.py`, `permission_repository.py` |
| 4 | לקוח וממשק | `network_client.py`, `gui.py` |
| כולם | אינטגרציה | `protocol.py`, `request_router.py`, `client_handler.py` |

## 6. תוכנית בדיקות

| מס׳ | נושא | אחראי |
|---|---|---|
| 01–04 | רישום והתחברות | 1 |
| 05–10 | העלאה, רשימה והורדה | 2 (10 עם 3) |
| 11–12 | הצגת הרשאות | 3 |
| 13–14 | התנתקות והפרדת זהויות | 1 |
| 15–16 | ניתוק והתמדה | 2 |
| 17–18 | שיתוף וביטול | 3 |
| 19–20 | שינוי שם ומחיקה | 2 |
| 21 | זיוף זהות | 1 |

לכל בדיקה מתעדים: קלט, צפוי, בפועל, PASS/FAIL ועדות.

## 7. Issues לפתיחה ב-GitHub

1. Authentication (תלמיד 1)
2. File management (תלמיד 2)
3. Permissions (תלמיד 3)
4. Network client and GUI (תלמיד 4)
5. Protocol, router and integration tests (כולם)

---

## 8. פרוטוקול (משימה 2)

### מבנה הודעה (מבוסס על `Protocol.py` הקיים)

1. 4 בתים: אורך ההודעה, big-endian.
2. `ProtocolMessage(command, data)`, כאשר `data` הוא מחרוזת JSON.
3. אם ה-JSON כולל `file_size`: מיד אחר כך בדיוק `file_size` בתים בינאריים.

```text
LOGIN    {"username": "daniel", "password": "demo"}
LOGIN    {"username": "daniel"}
ERROR    {"error_code": "INVALID_CREDENTIALS", "message": "Invalid username or password"}
```

תשובת הצלחה חוזרת עם אותה פקודה, ותשובת שגיאה עם `ERROR`.

### שינויים נדרשים בקוד

- `MAX_LENGTH`: כרגע 4GB. להגביל ל-64 KiB, ולבדוק **לפני** הקריאה.
- להגביל `file_size` ל-5 MiB, ולקרוא את הבתים עם `_recv_exact`.
- לעדכן את `COMMANDS` ואת `COMMANDS_WITH_DATA`.
- בחריגה בגודל לסגור את החיבור (כרגע `ProtocolError` משאיר אותו פתוח).
- לא להדפיס ללוג הודעות שמכילות סיסמה.

### פקודות

| פקודה | `data` בבקשה | `data` בהצלחה | שגיאות אפשריות |
|---|---|---|---|
| REGISTER | username, password | username | USERNAME_EXISTS |
| LOGIN | username, password | username | INVALID_CREDENTIALS |
| LOGOUT | – | – | NOT_AUTHENTICATED |
| UPLOAD_FILE | filename, folder_path, file_size + בתים | file_id | FILE_TOO_LARGE, INVALID_FILENAME |
| DOWNLOAD_FILE | file_id | filename, file_size + בתים | FILE_NOT_FOUND, PERMISSION_DENIED |
| LIST_MY_FILES | – | files | – |
| GET_FILE_PERMISSIONS | file_id | permissions | FILE_NOT_FOUND, PERMISSION_DENIED |
| DELETE_FILE | file_id | – | FILE_NOT_FOUND, PERMISSION_DENIED |
| RENAME_FILE | file_id, new_name | – | INVALID_FILENAME, PERMISSION_DENIED |
| SHARE_FILE | file_id, target_username, permissions | – | PERMISSION_DENIED, INVALID_REQUEST |
| REVOKE_PERMISSION | file_id, target_username | – | PERMISSION_DENIED, INVALID_REQUEST |
| LIST_SHARED_FILES | – | files | – |

כל פקודה מוגנת יכולה להחזיר גם `NOT_AUTHENTICATED`. כל פקודה יכולה להחזיר `INVALID_REQUEST`, `UNKNOWN_ACTION` או `DATABASE_ERROR`.

### שאלת חשיבה: למה `recv` יחיד לא מספיק?

TCP הוא זרם בתים ללא גבולות הודעה. `recv` יכול להחזיר רק חלק מההודעה, או חלק ממנה יחד עם תחילת הבאה. לכן קוראים בלולאה לפי האורך הידוע.
