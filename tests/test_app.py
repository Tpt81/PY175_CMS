import unittest
import shutil
import os
from app import app

class CMSTest(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        self.data_path = os.path.join(os.path.dirname(__file__), 'data')
        os.makedirs(self.data_path, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.data_path, ignore_errors=True)

    def create_document(self, name, content=""):
        with open(os.path.join(self.data_path, name), 'w') as file:
            file.write(content)

    def admin_session(self):
        with self.client as c:
            with c.session_transaction() as sess:
                sess['username'] = 'admin'
            return c
        
    
    def test_index(self):
        self.create_document("about.md")
        self.create_document("changes.txt")

        response = self.client.get("/")
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "text/html; charset=utf-8")
        self.assertIn("about.md", response.get_data(as_text=True))
        self.assertIn("changes.txt", response.get_data(as_text=True))
        
    def test_viewing_text_document(self):
        self.create_document("history.txt", content="1989 - Guido van Rossum starts developing Python.")

        with self.client.get("/history.txt") as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, "text/plain; charset=utf-8")
            self.assertIn('1989 - Guido van Rossum starts developing Python.', response.get_data(as_text=True))
    
    def test_error(self):
        with self.client.get("/test.txt") as response:
            self.assertEqual(response.status_code, 302)

        with self.client.get(response.headers['Location']) as response:    
            self.assertEqual(response.status_code, 200)
            self.assertIn("test.txt does not exist.", response.get_data(as_text=True))

        with self.client.get("/") as response:
            self.assertNotIn("text.txt does not exist.", response.get_data(as_text=True))

    def test_markdown(self):
        self.create_document("about.md", content = "**open source**")
        
        
        with self.client.get("/about.md") as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, "text/html; charset=utf-8")
            self.assertIn("<strong>open source</strong>", response.get_data(as_text=True))

    def test_edit(self):
        self.create_document("changes.txt")
        client = self.admin_session()
        with client.get("/changes.txt/edit") as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, "text/html; charset=utf-8")
            self.assertIn("<textarea", response.get_data(as_text=True))
            self.assertIn('<button type="submit"', response.get_data(as_text=True))


    def test_edit_signed_out(self):
        self.create_document('changes.txt')
        with self.client.get('/changes.txt/edit') as response:
            self.assertEqual(response.status_code, 302)
            follow_response = self.client.get(response.headers['Location'])
            self.assertIn("You must be signed in to do that", follow_response.get_data(as_text=True))
    
    def test_update(self):
        self.create_document("changes.txt")
        client = self.admin_session()
        response = client.post("/changes.txt",
                                    data={'content': "new content"})
        self.assertEqual(response.status_code, 302)

        follow_response = client.get(response.headers['Location'])
        self.assertIn("changes.txt has been updated", follow_response.get_data(as_text=True))

        with client.get("/changes.txt") as content_response:
            self.assertEqual(content_response.status_code, 200)
            self.assertIn("new content", content_response.get_data(as_text=True))

    def test_update_signed_out(self):
        self.create_document("changes.txt")
        response = self.client.post("/changes.txt", data={"content":"new content"})
        self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.headers['Location'])
        self.assertIn("You must be signed in to do that.", follow_response.get_data(as_text=True))

    def test_new_form(self):
        client = self.admin_session()
        with client.get("/new") as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content_type, "text/html; charset=utf-8")
            self.assertIn("<input", response.get_data(as_text=True))
            self.assertIn('button type="submit"', response.get_data(as_text=True))

    def test_new_form_signed_out(self):
        with self.client.get("/new") as response:
            self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.headers['Location'])
        self.assertIn("You must be signed in to do that.", follow_response.get_data(as_text=True))

            

    
    def test_add_new(self):
        client = self.admin_session()
        
        response = client.post('/create',
                                    data={'new_document': 'new.txt'},
                                    follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("new.txt has been created", response.get_data(as_text=True))

        response = self.client.get('/')
        self.assertIn("new.txt", response.get_data(as_text=True))

    def test_add_new_signed_out(self):
        response = self.client.post('/create', 
                                    data = {'new_document': 'new.txt'})
        self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.headers['Location'])
        self.assertIn("You must be signed in to do that.", follow_response.get_data(as_text=True))
    
    def test_create_new_without_filename(self):
        client = self.admin_session()

        response = client.post('/create', data={'title': ''})
        self.assertEqual(response.status_code, 422)
        self.assertIn("A name is required", response.get_data(as_text=True))

    def test_delete_file(self):
        self.create_document('test1.txt')
        client = self.admin_session()
        response = client.post('test1.txt/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("test1.txt has been deleted", response.get_data(as_text=True))
        
        response = client.get('/')
        self.assertNotIn('test1.txt', response.get_data(as_text=True))

    def test_delete_file_signed_out(self):
        self.create_document('test1.txt')
        response = self.client.post('test1.txt/delete')
        self.assertEqual(response.status_code, 302)
        follow_response = self.client.get(response.headers['Location'])
        self.assertIn("You must be signed in to do that.", follow_response.get_data(as_text=True))
    
    def test_login_form(self):
        with self.client.get('/users/signin') as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn("<input", response.get_data(as_text=True))
            self.assertIn('<button type="submit"', response.get_data(as_text=True))

    def test_good_credentials(self):
        response = self.client.post('/users/signin', data={
            'username': 'admin', 'password': 'secret'}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Welcome!", response.get_data(as_text=True))
        self.assertIn("Signed in as admin", response.get_data(as_text=True))

    def test_bad_credentials(self):
        response = self.client.post('/users/signin', data={
            'username': 'curious', 'password': 'george'})
        self.assertEqual(response.status_code, 422)
        self.assertIn("Invalid credentials", response.get_data(as_text=True))

    def test_signout(self):
        with self.client.post('/users/signout', data={
            'username':'admin', 'password':'secret'}, follow_redirects=True) as response:
            self.assertEqual(response.status_code, 200)
            self.assertIn("You have been signed out.", response.get_data(as_text=True))
            self.assertIn("Sign In", response.get_data(as_text=True))

if __name__ == "__main__":
    unittest.main()