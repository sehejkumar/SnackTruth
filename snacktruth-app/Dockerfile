# --- Build Stage --- #
FROM node:20-alpine AS build

# set the working directory
WORKDIR /app

#cope package files
COPY package*.json ./

#install dependencies
RUN npm ci

#copy the app

COPY . .

#build the app

RUN npm run build

# --- Run Stage --- #
FROM nginx:alpine

#copy build output to nginx folder

COPY --from=build /app/dist /usr/share/nginx/html

#use port 80
EXPOSE 80

#start server

CMD ["nginx", "-g", "daemon off;"]