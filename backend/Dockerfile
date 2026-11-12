# Étape 1 : compiler le projet avec Maven
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /app

# Les dépendances d'abord, gardées en cache tant que pom.xml ne change pas
COPY pom.xml ./
RUN mvn -B -q dependency:go-offline

# Les tests ne sont ni compilés ni lancés ici : ils tournent à part (voir README, « Tests »).
COPY src ./src
RUN mvn -B -q package -Dmaven.test.skip=true

# Étape 2 : une image légère qui contient seulement Java et le programme compilé
FROM eclipse-temurin:21-jre
WORKDIR /app

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /usr/sbin/nologin spring
COPY --from=build /app/target/*.jar app.jar
USER spring

EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
