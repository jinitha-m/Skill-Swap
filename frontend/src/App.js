import React, { useState, useEffect } from "react";
import axios from "axios";

function App() {
  const [skills, setSkills] = useState([]);
  const [selectedSkill, setSelectedSkill] = useState("");
  const [tutors, setTutors] = useState([]);

  // 🔹 Fetch available skills from Django backend
  useEffect(() => {
    axios
      .get("http://127.0.0.1:8000/api/ai/skills/")
      .then((res) => setSkills(res.data.skills || []))
      .catch((err) => console.error("Error fetching skills:", err));
  }, []);

  // 🔹 Handle tutor recommendation
  const handleRecommend = async () => {
    if (!selectedSkill) {
      alert("Please select a skill first!");
      return;
    }

    try {
      const res = await axios.post("http://127.0.0.1:8000/api/ai/recommend/", {
        email: "jinitha@vvce.ac.in", // ✅ must be your institutional email
        query: selectedSkill,
        top_n: 5,
      });

      setTutors(res.data.tutors || []);
    } catch (err) {
      console.error("Error fetching recommendations:", err);
      alert("Backend error — check Django server logs!");
    }
  };

  return (
    <div style={{ padding: "20px", textAlign: "center", fontFamily: "Poppins, sans-serif" }}>
      <h1 style={{ color: "#2b6777" }}>SkillSwap — AI Tutor Recommendations</h1>

      <div style={{ marginBottom: "20px" }}>
        <label htmlFor="skill">Choose a skill: </label>
        <select
          id="skill"
          value={selectedSkill}
          onChange={(e) => setSelectedSkill(e.target.value)}
          style={{
            padding: "5px",
            marginRight: "10px",
            borderRadius: "5px",
            border: "1px solid #ccc",
          }}
        >
          <option value="">-- select --</option>
          {skills.map((s, idx) => (
            <option key={idx} value={s}>
              {s}
            </option>
          ))}
        </select>

        <button
          onClick={handleRecommend}
          style={{
            backgroundColor: "#52ab98",
            color: "white",
            border: "none",
            padding: "8px 16px",
            borderRadius: "5px",
            cursor: "pointer",
          }}
        >
          Get Recommendations
        </button>
      </div>

      <h3>Results ({tutors.length})</h3>

      {tutors.length === 0 ? (
        <p>No tutors found.</p>
      ) : (
        <div style={{ textAlign: "left", marginLeft: "30%", width: "40%" }}>
          {tutors.map((t, idx) => (
            <div
              key={idx}
              style={{
                background: "#f8f9fa",
                padding: "10px",
                borderRadius: "8px",
                marginBottom: "10px",
                boxShadow: "0 2px 5px rgba(0,0,0,0.1)",
              }}
            >
              <strong>{t.name}</strong> —{" "}
              <em>{t.skills_can_teach.join(", ")}</em>
              <p>Score: {t.final_score}</p>
              <p>Confidence: {t.confidence}</p>
              <p>Reason: {t.reason.join(", ")}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default App; // ✅ Fixed: Export the correct component
