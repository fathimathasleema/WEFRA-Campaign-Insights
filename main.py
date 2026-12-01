#test
#print("Welcome to WEFRA Campaign Comments Insights_")
#print("Wefra Life -- Technical Assesment")

import database


def main():

    
    print("Starting of Campaign Insights Pipeline")
    database.create_tables()
    print("Database initialized successfully")

if __name__ == "__main__":  
    main()  