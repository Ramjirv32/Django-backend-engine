from django.urls import path
from . import views

urlpatterns = [
    # Home and search
    path("", views.home, name="home"),
    path("search/", views.search_university, name="search_university"),
    path("colleges/", views.all_colleges, name="all_colleges"),

    # Auth
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    # Admin dashboard & CRUD
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("add-university/", views.add_university, name="add_university"),
    path("edit-university/<str:uni_id>/", views.edit_university, name="edit_university"),
    path("delete-university/<str:uni_id>/", views.delete_university, name="delete_university"),

    # Pending requests (admin)
    path("admin/pending-requests/", views.pending_requests, name="pending_requests"),
    path("admin/approve/<str:req_id>/", views.approve_request, name="approve_request"),
    path("admin/reject/<str:req_id>/", views.reject_request, name="reject_request"),
    path("admin/edit-request/<str:req_id>/", views.edit_request, name="edit_request"),

    # Export
    path("export/csv/", views.export_universities_csv, name="export_universities_csv"),
    path("export/pdf/", views.export_universities_pdf, name="export_universities_pdf"),
    
    #upload
    path("admin-upload/", views.admin_upload_colleges, name="admin-upload"),
    path("chatbot/ask/", views.chatbot_ask, name="chatbot_ask"),


    path("questions/", views.admin_mbti_dashboard, name="admin_mbti_dashboard"),

path("questions/add/", views.add_question, name="add_question"),
path("questions/edit/<int:question_id>/", views.edit_question, name="edit_question"),
path("questions/delete/<int:question_id>/", views.delete_question, name="delete_question"),



# MBTI Test
# app/urls.py - add these imports at top if needed:
# from . import views

# add these paths in urlpatterns:
path("admin/mbti/results/", views.admin_mbti_results, name="admin_mbti_results"),
path("admin/mbti/results/<int:result_id>/", views.admin_mbti_result_detail, name="admin_mbti_result_detail"),
path("admin/mbti/analytics/", views.admin_mbti_analytics, name="admin_mbti_analytics"),
path("admin/mbti/export/csv/", views.export_mbti_results_csv, name="export_mbti_results_csv"),
path("admin/mbti/export/pdf/", views.export_mbti_results_pdf, name="export_mbti_results_pdf"),
path("admin/mbti/results/<int:result_id>/delete/", views.delete_mbti_result, name="delete_mbti_result"),
path("mbti/upload/", views.upload_mbti_questions, name="upload_mbti_questions"),

path("student/login/", views.student_login, name="student_login"),
path("student/signup/", views.student_signup, name="student_signup"),
path("student/dashboard/", views.student_dashboard, name="student_dashboard"),


    path('mbti/start/', views.mbti_test, name='mbti_test'),
    path('mbti/submit/', views.submit_mbti, name='submit_mbti'),
    path('mbti/result/', views.mbti_result, name='mbti_result'),
    path("student/mbti/results/", views.student_mbti_results, name="student_mbti_results"),

# ---------- STUDENT ADMIN -----------

path("admin/students/", views.admin_students, name="admin_students"),
path("admin/students/<str:student_id>/", views.admin_student_detail, name="admin_student_detail"),
path("admin/students/delete/<str:student_id>/", views.admin_student_delete, name="admin_student_delete"),
path("admin/students/export/csv/", views.admin_students_export_csv, name="admin_students_export_csv"),


path("admin/mbti/students/", views.students_list, name="students_list"),

# TEST ENDPOINT - for curl testing
path("test-add-university/", views.test_add_university, name="test_add_university"),
path("test-fetch-gemini/", views.test_fetch_gemini, name="test_fetch_gemini"),

]
