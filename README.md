## Creating a git repository from local folder. Go to git bash and run below commands to create a new fresh repository from local folder / code.


git init -b main

git add .

git commit -m "Initial commit"

git remote add origin https://www.github.com/<your_git_hub_account>/<repo_name>\
git push -u origin main


#### or with read me
echo "# Learn_AI" >> README.md

git init

git add README.md

git commit -m "first commit"

git branch -M main

git remote add origin https://github.com/chiragmeghani/Learn_AI.git

git push -u origin main

### In case you add wrong origin by mistake, then use below command to remove origin and then add the correct one again.

git remote remove origin
