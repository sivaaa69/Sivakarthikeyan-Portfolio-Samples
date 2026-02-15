class Event:
    def __init__(self, event_id, event_name, description, criteria, location, start_date, end_date, group_id):
        self.__event_id = event_id
        self.__event_name = event_name
        self.__description = description
        self.__criteria = criteria
        self.__location = location
        self.__start_date = start_date
        self.__end_date = end_date
        self.__group_id = group_id

    def get_event_id(self):
        return self.__event_id
     
    def get_event_name(self):
        return self.__event_name
     
    def get_criteria(self):
        return self.__criteria
     
    def get_description(self):
        return self.__description
     
    def get_location(self):
        return self.__location
     
    def get_start_date(self):
        return self.__start_date
     
    def get_end_date(self):
        return self.__end_date
     
    def get_group_id(self):
        return self.__group_id
     
    @classmethod
    def from_database_row(cls, row_data):
        """
        Create Group object from database row
        Assumes SELECT order matches table columns
        """
        return cls(
            event_id=row_data[0],
            event_name=row_data[1],
            description=row_data[2],
            criteria=row_data[3],
            location=row_data[4],
            start_date=row_data[5],
            end_date=row_data[6],
            group_id=row_data[7]
        )