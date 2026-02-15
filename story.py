class Story:
    def __init__(self, title, date, description, account_id, sentiment, image_file, latitude=None, longitude=None, todays_image_file=None, todays_comment=None, created_date=None, updated_date=None, author_name=None):
        self.__story_id = 0
        self.__title = title
        self.__date = date
        self.__description = description
        self.__account_id = account_id
        self.__sentiment = sentiment
        self.__image_file = image_file
        self.__todays_image_file = todays_image_file
        self.__todays_comment = todays_comment
        self.__created_date = created_date 
        self.__updated_date = updated_date  
        self.__author_name = author_name
        self.__latitude = latitude
        self.__longitude = longitude
        
        self.comments = []
        self.likes_count = 0

    # --- Getters ---
    def get_story_id(self): return self.__story_id
    def get_title(self): return self.__title
    def get_date_of_memory(self): return self.__date
    def get_description(self): return self.__description
    def get_account_id(self): return self.__account_id
    def get_sentiment(self): return self.__sentiment
    def get_image_filename(self): return self.__image_file
    def get_latitude(self): return self.__latitude
    def get_longitude(self): return self.__longitude
    def get_author_name(self): return self.__author_name
    def get_todays_image_file(self): return self.__todays_image_file
    def get_todays_comment(self): return self.__todays_comment

    # --- Setters ---
    def set_story_id(self, story_id): self.__story_id = story_id
    def set_title(self, title): self.__title = title
    def set_date_of_memory(self, date): self.__date = date
    def set_description(self, description): self.__description = description
    def set_account_id(self, account_id): self.__account_id = account_id
    def set_sentiment(self, sentiment): self.__sentiment = sentiment
    def set_image_filename(self, image_file): self.__image_file = image_file
    def set_latitude(self, latitude): self.__latitude = latitude
    def set_longitude(self, longitude): self.__longitude = longitude
    def set_author_name(self, name): self.__author_name = name
    def set_todays_image_file(self, filename): self.__todays_image_file = filename
    def set_todays_comment(self, comment): self.__todays_comment = comment