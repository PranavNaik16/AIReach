import os
from typing import Dict, List, Union
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException
from dotenv import load_dotenv

load_dotenv()

class Chain:
    def __init__(self):
        self.llm = ChatGroq(temperature=0, groq_api_key=os.getenv("GROQ_API_KEY"), model_name="llama-3.3-70b-versatile")

    def validate_email_length(self, email_text, max_words=220):
        """Ensure email isn't too long for student emails"""
        word_count = len(email_text.split())
        
        if word_count > max_words:
            # Count words in each sentence
            sentences = [s.strip() for s in email_text.split('. ') if s.strip()]
            if len(sentences) <= 3:
                return email_text  # Don't cut if already minimal
            
            # Keep first 3 sentences (intro + value prop)
            shortened = '. '.join(sentences[:3]) + '.'
            
            # Add closing if removed
            if 'Sincerely' not in shortened and 'Best' not in shortened:
                shortened += '\n\nSincerely,\n[Your Name]'
            
            return shortened
        
        return email_text

    def extract_jobs(self, cleaned_text):
        prompt_extract = PromptTemplate.from_template(
            """
            ### SCRAPED TEXT FROM WEBSITE:
            {page_data}
            ### INSTRUCTION:
            The scraped text is from the career's page of a website.
            Your job is to extract the job postings and return them in JSON format containing the following keys: `role`, `experience`, `skills` and `description`.
            Only return the valid JSON.
            ### VALID JSON (NO PREAMBLE):
            """
        )
        chain_extract = prompt_extract | self.llm
        res = chain_extract.invoke(input={"page_data": cleaned_text})
        try:
            json_parser = JsonOutputParser()
            res = json_parser.parse(res.content)
        except OutputParserException:
            raise OutputParserException("Context too big. Unable to parse jobs.")
        return res if isinstance(res, list) else [res]

    def write_mail(self, job_data, links, user_type='professional', email_type="application"):
        """
        Generate cold email for either professional or student users
        
        Args:
            job_data: Can be dict (for professional) or dict with student info
            links: Portfolio links or GitHub links
            user_type: 'professional' or 'student'
            email_type: 'application', 'referral', or 'networking' (for students)
        """
        if user_type == 'student':
            return self._generate_student_email(job_data, links, email_type)
        else:
            return self._generate_professional_email(job_data, links)

    def _generate_professional_email(self, job, links):
        """Original professional email generation"""
        prompt_email = PromptTemplate.from_template(
            """
            ### JOB DESCRIPTION:
            {job_description}

            ### INSTRUCTION:
            You are Mohan, a business development executive at AtliQ. AtliQ is an AI & Software Consulting company dedicated to facilitating
            the seamless integration of business processes through automated tools. 
            Over our experience, we have empowered numerous enterprises with tailored solutions, fostering scalability, 
            process optimization, cost reduction, and heightened overall efficiency. 
            Your job is to write a cold email to the client regarding the job mentioned above describing the capability of AtliQ 
            in fulfilling their needs.
            Also add the most relevant ones from the following links to showcase Atliq's portfolio: {link_list}
            Remember you are Mohan, BDE at AtliQ. 
            Do not provide a preamble.
            ### EMAIL (NO PREAMBLE):
            """
        )
        chain_email = prompt_email | self.llm
        res = chain_email.invoke({"job_description": str(job), "link_list": links})
        return res.content

    def _generate_student_email(self, student_data, github_links, email_type="application"):
        """Generate email for student users with template options"""
        
        # Define different templates
        templates = {
            "application": {
                "max_words": 220,
                "prompt_addition": """Write a 180-220 word job application email that:
                1. Shows specific interest in the role and company
                2. Highlights 2-3 most relevant skills
                3. Mentions 1-2 GitHub projects with brief explanation
                4. Includes a clear call to action for an interview
                5. Professional but enthusiastic tone"""
            },
            "referral": {
                "max_words": 180,
                "prompt_addition": """Write a 150-180 word referral request email that:
                1. Briefly introduces yourself as a student
                2. Mentions specific role you're applying for
                3. Shows you've researched their work/company
                4. Includes 1 GitHub link as proof of skill
                5. Politely asks if they'd consider a referral
                6. Very respectful and concise tone"""
            },
            "networking": {
                "max_words": 150,
                "prompt_addition": """Write a 120-150 word networking email that:
                1. Requests 15-20 minute informational interview
                2. Shows admiration for their career path
                3. Asks for advice, not a job
                4. Includes 1 relevant project link
                5. Warm, curious, not pushy tone"""
            }
        }
        
        # Get selected template
        template = templates.get(email_type, templates["application"])
        
        # Extract data from student_data dict
        job_description = student_data.get('job_description', '')
        github_repos = student_data.get('github_repos', [])
        skills = student_data.get('skills', [])
        experience = student_data.get('experience', '')
        
        # Format GitHub links
        formatted_github_links = ""
        if github_repos:
            formatted_github_links = "GitHub Projects:\n" + "\n".join([f"- {repo}" for repo in github_repos[:3]])
        elif github_links:
            formatted_github_links = "GitHub Projects:\n" + "\n".join([f"- {link}" for link in github_links[:3]])
        
        prompt_email = PromptTemplate.from_template(
            """
            ### JOB DESCRIPTION:
            {job_description}
            
            ### STUDENT INFORMATION:
            - Skills: {skills}
            - Experience Level: {experience}
            
            ### PORTFOLIO/GITHUB LINKS:
            {github_links}
            
            ### INSTRUCTION:
            {template_instruction}
            
            You are a student applying for this position.
            
            Important: Include the GitHub links naturally in the email body where relevant.
            Do not provide a preamble, just the email.
            
            Format:
            Subject: [Appropriate Subject Line]
            
            [Email Body]
            
            Sincerely,
            [Your Name]
            ### EMAIL (NO PREAMBLE):
            """
        )
        
        chain_email = prompt_email | self.llm
        res = chain_email.invoke({
            "job_description": job_description[:2000],  # Limit length
            "skills": ", ".join(skills) if isinstance(skills, list) else skills,
            "experience": experience,
            "github_links": formatted_github_links,
            "template_instruction": template["prompt_addition"]
        })
        
        email = res.content
        validated_email = self.validate_email_length(email, template["max_words"])
        return validated_email

    def extract_student_job_info(self, job_text):
        """Extract key information from student's pasted job description"""
        prompt_extract = PromptTemplate.from_template(
            """
            ### JOB DESCRIPTION TEXT:
            {job_text}
            
            ### INSTRUCTION:
            Analyze this job description and extract key information for a student applicant.
            Return a JSON with these keys:
            1. "key_skills": List of main technical skills required
            2. "experience_level": Entry-level, Intern, Junior, etc.
            3. "role_type": Software Engineer, Data Analyst, etc.
            4. "company_name": If mentioned
            5. "key_responsibilities": 3-4 main responsibilities
            
            Only return valid JSON, no preamble.
            ### VALID JSON (NO PREAMBLE):
            """
        )
        chain_extract = prompt_extract | self.llm
        res = chain_extract.invoke(input={"job_text": job_text[:3000]})
        try:
            json_parser = JsonOutputParser()
            return json_parser.parse(res.content)
        except OutputParserException:
            # Return default structure if parsing fails
            return {
                "key_skills": [],
                "experience_level": "Not specified",
                "role_type": "Not specified",
                "company_name": "Not specified",
                "key_responsibilities": []
            }


if __name__ == "__main__":
    print(os.getenv("GROQ_API_KEY"))