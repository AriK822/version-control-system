import os, sys
from arivc.arivc import VersionControl



def view_commands():
    print("arivc help  ->  View commands and info")
    print("arivc init  ->  initialize Arivc")
    print("arivc commit <message>  ->  commit current directory as <message>")
    print("arivc log  ->  View all commits")
    print("arivc checkout <commit>  ->  Roll back to version")


def main(argv=None):
    if argv is None: argv = sys.argv[1:]
    if len(argv) < 1: print('Try "arivc help" to view commands.'); return

    path = os.getcwd()
    if argv[0] == "help": view_commands(); return
    if argv[0] == "init": VersionControl(path).initialize_data_folder(); return

    if not VersionControl(path).get_data_folder(): print("Arivc is not initialized."); return
        
    if argv[0] == "commit":
        if len(argv) < 2: print("Commit message was not specified."); return
        if len(argv) > 2: print("Undefined commands for 'commit'. Try 'arivc help'."); return
        result = VersionControl(path).commit(argv[1])
        print(f"Added '{argv[1]}'" if result else "No changes to commit!")
        return

    if argv[0] == "log": 
        result = VersionControl(path).log()
        print(result)
        return
    
    if argv[0] == "checkout":
        if len(argv) < 2: print("Commit hash was not specified."); return
        if len(argv) > 2: print("Undefined commands for 'commit'. Try 'arivc help'."); return
        result = VersionControl(path).checkout(argv[1])
        
        if not result[0]: print(result[1]); return
        print(f"Root is now at {result[1][:10]}.")
        return
    
    print('Unknown command. Try "arivc help" to view commands.')
    return


if __name__ == "__main__":
    main()
