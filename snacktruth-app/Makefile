.DEFAULT_GOAL := all
SHELL         := bash

#PRETTIER := npx prettier
#ESLINT   := npx eslint
NPM      := npm
AWS      := aws


BUILD_DIR := dist
SRC_DIR   := src
S3_BUCKET := snacktruth.me

# get git config
config:
	git config -l


# get git status
status:
	make --no-print-directory clean
	@echo
	git branch
	git remote -v
	git status

# download files from the snacktruth code repo
pull:
	make --no-print-directory clean
	@echo
	git pull
	git status

# upload files to the snacktruth code repo
MSG ?= another commit
push:
	make --no-print-directory clean
	@echo
	git add -u
	git commit -m "$(MSG)"
	git push
	git status


# auto format the code
#format:
#	$(PRETTIER) --write "$(SRC_DIR)/**/*.{js,jsx,ts,tsx,json,css,html}"


# auto lint the code
#lint:
#	$(ESLINT) --max-warnings=0 "$(SRC_DIR)/**/*.{js,jsx,ts,tsx}"


# builds the website
build:
	[ -f package-lock.json ] && $(NPM) ci || $(NPM) install
	$(NPM) run build

# allows local development
dev: 
	[ -d node_modules ] || $(NPM) install
	$(NPM) run dev

# Install testing dependencies (Jest + Babel)
test-setup:
	npm install --save-dev \
		jest \
		@testing-library/react \
		@testing-library/jest-dom \
		@testing-library/user-event \
		jest-environment-jsdom \
		babel-jest \
		@babel/preset-env \
		@babel/preset-react \
		identity-obj-proxy

# Run tests
test:
	npm test


# deploys website
deploy: build
	@test -n "$(S3_BUCKET)" || (echo "S3_BUCKET not set"; exit 1)
	$(AWS) s3 sync $(BUILD_DIR)/ s3://$(S3_BUCKET)/ --delete
	@if [ -n "$(CF_DISTRIBUTION_ID)" ]; then \
		echo "Invalidating CloudFront cache..."; \
		$(AWS) cloudfront create-invalidation --distribution-id $(CF_DISTRIBUTION_ID) --paths "/index.html"; \
	else \
		echo "No CloudFront distribution set; skipping invalidation."; \
	fi

# remove temporary files
clean:
	rm -rf node_modules
	rm -rf $(BUILD_DIR)

all: 
