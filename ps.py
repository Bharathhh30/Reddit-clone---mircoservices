comments = [
    {
        "id": 1,
        "text": "First comment",
        "replies": [
            {
                "id": 2,
                "text": "Reply to first comment",
                "replies": []
            },
            {
                "id": 3,
                "text": "Another reply",
                "replies": [
                    {
                        "id": 4,
                        "text": "Nested reply",
                        "replies": []
                    }
                ]
            }
        ]
    },
    {
        "id": 5,
        "text": "Second top-level comment",
        "replies": []
    }
]


def recursion(comments,count):

    # base case

    if not comments:
        return 0
    # count = 0
    for c  in comments:
        print(c)
        return recursion(c["replies"],count+1)

print(recursion(comments,count=0))