FROM node:20-alpine

WORKDIR /app/frontend/angular-app

COPY frontend/angular-app/package.json /app/frontend/angular-app/package.json
RUN npm install

COPY frontend/angular-app /app/frontend/angular-app

EXPOSE 4200
CMD ["npm", "run", "start"]
