from rest_framework.decorators import api_view
from rest_framework.response import Response
from backend.db import skills_collection

@api_view(['POST'])
def add_skill(request):
    data = request.data
    skill_name = data.get("name")

    if not skill_name:
        return Response({"error": "Skill name is required"}, status=400)

    if skills_collection.find_one({"name": skill_name}):
        return Response({"error": "Skill already exists"}, status=400)

    skills_collection.insert_one({"name": skill_name})
    return Response({"message": "Skill added successfully"})

@api_view(['GET'])
def list_skills(request):
    skills = list(skills_collection.find({}, {"_id": 0}))
    return Response({"skills": skills})
