from rest_framework.decorators import api_view
from rest_framework.response import Response
from recommendations.skill_matcher import recommend_tutors

@api_view(['POST'])
def get_recommendations(request):
    data = request.data
    email = data.get("email")
    skill = data.get("skill")

    if not email or not skill:
        return Response({"error": "Email and skill are required"}, status=400)

    tutors = recommend_tutors(skill, email, top_n=5)
    return Response({"tutors": tutors})
