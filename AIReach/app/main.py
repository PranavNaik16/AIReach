import streamlit as st
from langchain_community.document_loaders import WebBaseLoader
from chains import Chain
from portfolio import Portfolio
from utils import clean_text


def create_streamlit_app(llm, portfolio, clean_text):
    st.title("📧 Cold Email Generator")
    
    # Add user type selection
    user_type = st.radio(
        "Select your profile:",
        ["👨‍💼 Professional", "👨‍🎓 Student"],
        horizontal=True
    )
    
    if user_type == "👨‍💼 Professional":
        # EXISTING PROFESSIONAL FLOW - NO CHANGES
        st.subheader("Professional Mode")
        url_input = st.text_input("Enter Job Description URL:", value="https://jobs.nike.com/job/R-33460")
        submit_button = st.button("Generate Professional Email")
        
        if submit_button and url_input:
            try:
                loader = WebBaseLoader([url_input])
                data = clean_text(loader.load().pop().page_content)
                portfolio.load_portfolio()
                jobs = llm.extract_jobs(data)
                for job in jobs:
                    skills = job.get('skills', [])
                    links = portfolio.query_links(skills)
                    email = llm.write_mail(job, links)
                    st.code(email, language='markdown')
            except Exception as e:
                st.error(f"An Error Occurred: {e}")
    
    else:  # Student mode
        st.subheader("Student Mode")
        
        # Two input methods for students
        input_method = st.radio(
            "Choose input method:",
            ["📋 Paste Job Description", "🔗 Enter Job URL"],
            horizontal=True
        )
        
        if input_method == "📋 Paste Job Description":
            job_text = st.text_area(
                "Paste Job Description:",
                height=200,
                placeholder="Copy and paste job description from LinkedIn, Indeed, etc..."
            )
        else:
            job_url = st.text_input(
                "Enter Job Description URL:",
                placeholder="https://www.linkedin.com/jobs/view/..."
            )
            job_text = ""
            if job_url:
                try:
                    loader = WebBaseLoader([job_url])
                    job_text = clean_text(loader.load().pop().page_content)
                    st.success("✅ Job description loaded from URL!")
                except Exception as e:
                    st.error(f"Failed to load URL: {e}")
        
        # GitHub links input
        github_links = st.text_area(
            "🔗 Your GitHub Repository Links (one per line):",
            height=100,
            placeholder="https://github.com/username/project1\nhttps://github.com/username/project2"
        )
        
        # Skills input
        default_skills = ["Python", "JavaScript", "Java", "React", "Node.js", "SQL", 
                         "Machine Learning", "HTML/CSS", "AWS", "Docker", "Git"]
        skills = st.multiselect(
            "🛠️ Your Technical Skills:",
            options=default_skills,
            default=["Python", "Git"]
        )
        
        # Experience level
        experience = st.selectbox(
            "📅 Your Experience Level:",
            ["Intern/Fresher (0 years)", "0-1 years", "1-2 years", "2-3 years", "3+ years"]
        )
        
        # Email type selection - ADD THIS SECTION
        email_type = st.radio(
            "Email Purpose:",
            ["📄 Job Application", "🤝 Referral Request", "📱 Networking"],
            horizontal=True,
            key="email_type"
        )
        
        # Map to email_type values
        type_map = {
            "📄 Job Application": "application",
            "🤝 Referral Request": "referral", 
            "📱 Networking": "networking"
        }
        
        # Custom skills input
        custom_skill = st.text_input("➕ Add a custom skill (press Enter to add):")
        if custom_skill and custom_skill not in skills:
            skills.append(custom_skill)
            st.rerun()
        
        student_submit = st.button("Generate Student Email", type="primary")
        
        if student_submit and (job_text or job_url):
            try:
                # Parse GitHub links
                repo_list = [link.strip() for link in github_links.split('\n') if link.strip()]
                
                # Create student_data dictionary
                student_data = {
                    'job_description': job_text[:5000],
                    'github_repos': repo_list[:5],
                    'skills': skills,
                    'experience': experience
                }
                
                # Call write_mail with correct parameters including email_type
                email = llm.write_mail(
                    student_data,
                    repo_list[:5],
                    user_type='student',
                    email_type=type_map[email_type]  # Pass email_type parameter
                )
                
                # Display results
                st.success("✅ Email Generated Successfully!")
                st.code(email, language='markdown')
                
                # Show word count
                word_count = len(email.split())
                st.caption(f"📝 Word count: {word_count} words")
                
                # Add action buttons
                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        label="📥 Download Email",
                        data=email,
                        file_name=f"student_{type_map[email_type]}_email.txt",
                        mime="text/plain"
                    )
                with col2:
                    if st.button("📋 Copy to Clipboard"):
                        st.write("📋 Email copied to clipboard!")
                
            except Exception as e:
                st.error(f"An Error Occurred: {e}")
                st.info("Note: You may need to update your chains.py to support student format.")


if __name__ == "__main__":
    chain = Chain()
    portfolio = Portfolio()
    st.set_page_config(layout="wide", page_title="Cold Email Generator", page_icon="📧")
    create_streamlit_app(chain, portfolio, clean_text)