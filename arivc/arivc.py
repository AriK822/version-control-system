import os, shutil, sys
import sqlite3
from hashlib import sha256



class Tree:
    def __init__(self, path:str):
        self.conn = sqlite3.connect(f"{path}/.vc_data/tree.db")
        self.cursor = self.conn.cursor()

        self.cursor.execute("""CREATE TABLE IF NOT EXISTS tree (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hash TEXT NOT NULL,
            name TEXT NOT NULL,
            parent TEXT,
            type TEXT NOT NULL -- file/folder/commit
            );	""")
        

    def add_row(self, hash:str, name:str, parent:str|None=None, typee:str="file"):
        if typee != "commit":
            self.cursor.execute("SELECT * FROM tree WHERE hash = ? AND name = ? AND parent = ? AND type = ?", 
                                (hash, name, parent, typee))
            if self.cursor.fetchone(): return False

        else:
            self.cursor.execute("SELECT * FROM tree WHERE type = ? order by rowid desc LIMIT 1", ("commit", ))
            result = self.cursor.fetchone()
            if result: 
                if result[1] == hash: return False

        self.cursor.execute("INSERT INTO tree (hash, name, parent, type) VALUES (?, ?, ?, ?)", 
                            (hash, name, parent, typee))
        self.conn.commit()
        return True


    def get_full_commit(self, hash:str) -> tuple[bool, str]:
        self.cursor.execute(f"SELECT hash FROM tree WHERE type = ? AND hash LIKE ?", ("commit", f"%{hash}%"))
        result = self.cursor.fetchall()
        if len(result) > 1: return (False, "Commit hash wasn't specifiyed enough.")
        if len(result) < 1: return (False, "Commit doesn't exist.")
        return (True, result[0][0])


    def get_commits(self):
        self.cursor.execute("SELECT hash, name FROM tree WHERE type = ?", ("commit", ))
        return self.cursor.fetchall()
    

    def get_children(self, hash:str) -> list[list[str]]:
        self.cursor.execute("SELECT hash, name, type FROM tree WHERE parent = ?", (hash, ))
        return self.cursor.fetchall()
    

    def exit(self):
        self.conn.close()


    def DEBUG_print_DB(self):
        self.cursor.execute("SELECT * FROM tree")
        for row in self.cursor.fetchall():
            print(" - ".join([str(i)[:30] for i in row]))


    def DEBUG_DELETE_ALL(self):
        self.cursor.execute("DELETE FROM tree")
        self.conn.commit()
    


class VersionControl:
    def __init__(self, path:str, command=True):
        self.path = path
        self.ignore_names = [".vc_data", "git clone.py"]


    def get_data_folder(self):
        return os.path.exists(f"{self.path}/.vc_data") and os.path.exists(f"{self.path}/.vc_data/archive")


    def initialize_data_folder(self):
        if not os.path.exists(f"{self.path}/.vc_data"):
            os.mkdir(f"{self.path}/.vc_data")
        if not os.path.exists(f"{self.path}/.vc_data/archive"):
            os.mkdir(f"{self.path}/.vc_data/archive")

    
    def commit(self, message:str):
        db = Tree(self.path)
        root_hash = self.scan_tree(self.path, db)
        result = db.add_row(root_hash, message, None, "commit")
        db.exit()
        return result


    def scan_tree(self, path:str, db:Tree):
        data = os.scandir(path)
        names_and_hashs = []

        for file in data:
            if file.name in self.ignore_names: continue
            if file.is_file():
                hash = sha256()

                with open(file.path, "rb") as f:
                    buffer = True
                    while buffer:
                        buffer = f.read(1000)
                        hash.update(buffer)

                hash = str(hash.hexdigest())
                if not os.path.exists(f"{self.path}/.vc_data/archive/{hash}.bin"):
                    with open(file.path, "rb") as f:
                        with open(f"{self.path}/.vc_data/archive/{hash}.bin", "wb") as in_f:
                            buffer = True
                            while buffer:
                                buffer = f.read(1000)
                                in_f.write(buffer)
                
                names_and_hashs.append((file.name, hash, "file"))

            else:
                names_and_hashs.append((file.name, self.scan_tree(file.path, db), "folder"))


        names_and_hashs.sort(key=lambda t:t[0])

        root_hash = sha256()
        for name, hash, typee in names_and_hashs:
            root_hash.update((name + hash).encode())

        root_hash = str(root_hash.hexdigest())

        for name, hash, typee in names_and_hashs:
            db.add_row(hash, name, root_hash, typee)

        return root_hash
    

    def log(self):
        return "\n".join([f"{row[0][:20]} - {row[1]}" for row in Tree(self.path).get_commits()])
    

    def build_files(self, parent_hash:str, parent_path:str):
        data = Tree(self.path).get_children(parent_hash)
        for hash, name, type in data:
            if type == "file":
                with open(f"{self.path}/.vc_data/archive/{hash}.bin", "rb") as out_f:
                    with open(f"{parent_path}/{name}", "wb") as in_f:
                        buffer = True
                        while buffer:
                            buffer = out_f.read(1000)
                            in_f.write(buffer)

            else:
                os.mkdir(f"{parent_path}/{name}")
                self.build_files(hash, f"{parent_path}/{name}")


    def checkout(self, hash:str) -> tuple[bool, str]:
        db = Tree(self.path)
        result = db.get_full_commit(hash)
        if not result[0]: return result
        commit_hash = result[1]

        for file in os.scandir(self.path):
            if file.name in self.ignore_names: continue
            if file.is_file(): os.remove(file.path)
            else: shutil.rmtree(file.path)

        self.build_files(commit_hash, self.path)
        return (True, commit_hash)

