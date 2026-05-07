import React, { useEffect, useState } from "react";
import MemberCard from "../components/MemberCard.jsx";
import { getContributors, getIssues } from "../services/gitlab.jsx";

const About = () => {
  const [members, setMembers] = useState([
    {
      name: "Sara Sandoval",
      role: "Backend",
      imgSrc: "/sara.jpg",
      bio: "Hello my name is Sara, I am currently majoring in Computer Science and it is my third year at UT Austin. I am from El Paso, Texas. In my free time I like hanging out with my friends and watching movies.",
      responsibilities: "API design, Postman docs, Technical report",
      commits: 0,
      issues: 0,
      tests: "--",
    },
    {
      name: "Fabian Medina",
      role: "Frontend",
      imgSrc: "/fabian.jpg",
      bio: "Hello my name is Fabian, I am a 3rd year CS major at UT Austin with a minor in RTF. I am from San Antonio, Texas. In my free time, I enjoy attending concerts and thrifting.",
      responsibilities: "User stories, Ingredient/Brand instances, Dietary icons, Media updates",
      commits: 0,
      issues: 0,
      tests: "10",
    },
    {
      name: "Leul Teka",
      role: "Backend",
      imgSrc: "/leul.jpeg",
      bio: "Hi, my name is Leul! I am a senior majoring in Computer Science at UT Austin. I'm from Richardson, Texas. In my free time, I enjoy playing music (the Trombone) and working out.",
      responsibilities: "About page, AI report, About updates, Scraping and API Calling, Database Management",
      commits: 0,
      issues: 0,
      tests: "--",
    },
    {
      name: "Kylee Sigler",
      role: "Frontend",
      imgSrc: "/kylee.jpeg",
      bio: "Hi, my name is Kylee! I am a 3rd year computer science major at UT Austin with a minor in business. I am originally from Houston, Texas. In my free time I enjoy trying new restaurants, crafting, and watching movies!",
      responsibilities: "Site Management, Build files, Ingredient Rationale, Testing",
      commits: 0,
      issues: 0,
      tests: "13",
    },
    {
      name: "Sehej Kumar",
      role: "Frontend",
      imgSrc: "/sehej.jpg",
      bio: "Hi, my name is Sehej and I am a 2nd year CS major! I am from Plano, Texas. In my free time, I love to work out, play soccer, and listen to music!",
      responsibilities: "Landing page, Slideshow, Model Pages, Scraping and API Calling",
      commits: 0,
      issues: 0,
      tests: "--",
    },
  ]);

  useEffect(() => {
    getContributors()
      .then((contributors) => {
        setMembers((prev) =>
          prev.map((m) => {
            const memberFirst = (m.name || "").split(" ")[0]?.toLowerCase();
            const match = contributors.find((c) => {
              const cFirst = (c.name || "").split(" ")[0]?.toLowerCase();
              return cFirst === memberFirst;
            });
            const commits = match?.commits ?? 0;
            return { ...m, commits };
          })
        );
      })
      .catch(() => {});

    getIssues({ per_page: 100, state: "all" })
      .then((issues) => {
        setMembers((prev) =>
          prev.map((m) => {
            const memberFirst = (m.name || "").split(" ")[0]?.toLowerCase();
            const issuesCount = issues.filter((i) => {
              const authorFirst = (i.author?.name || "").split(" ")[0]?.toLowerCase();
              return authorFirst === memberFirst;
            }).length;
            return { ...m, issues: issuesCount };
          })
        );
      })
      .catch(() => {});
  }, []);

  const totalCommits = members.reduce((sum, member) => sum + member.commits, 0);
  const totalIssues = members.reduce((sum, member) => sum + member.issues, 0);


  return (
    <div className="container mx-auto px-6 py-12">
      <section className="mb-10">
        <h1 className="text-3xl font-bold mb-4">About SnackTruth</h1>
        <p className="text-gray-700">
          SnackTruth helps users discover which popular brands and food items may negatively impact health and
          wellbeing. We highlight harmful ingredients, their effects, and provide safer alternatives. This site contains
          3 key models: foods, brands, and ingredients. Each model will have multiple instances and can connect to other
          instances of other models. This is intended for anyone to use as being informed about the effects of what you
          are eating should be shared to anyone. 
        </p>
      </section>

      <section className="mb-10">
        <h2 className="text-2xl font-semibold mb-4">Project Links</h2>
        <ul className="list-disc list-inside text-green-700">
          <li>
            <a href="https://gitlab.com/55085_10/cs373-fall-2025-55085_10" className="underline">GitLab Repository</a>
          </li>
          <li>
            <a href="https://documenter.getpostman.com/view/48861002/2sB3QGsAZH" className="underline">Postman API Collection</a>
          </li>
        </ul>
      </section>

      <section className="mb-10">
        <h2 className="text-2xl font-semibold mb-6">Meet the Team</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {members.map((m) => (
            <MemberCard
              key={m.name}
              name={m.name}
              role={m.role}
              imgSrc={m.imgSrc}
              bio={m.bio}
              responsibilities={m.responsibilities}
              commits={m.commits}
              issues={m.issues}
              tests={m.tests}
            />
          ))}
        </div>
      </section>

      <section className="mb-10">
      <h2 className="text-2xl font-semibold mb-4">Project Stats</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
        <div className="bg-gray-100 p-4 rounded-lg">
          <p className="text-3xl font-bold">{totalCommits}</p>
          <p className="text-gray-600">Total Commits</p>
        </div>
        <div className="bg-gray-100 p-4 rounded-lg">
          <p className="text-3xl font-bold">{totalIssues}</p>
          <p className="text-gray-600">Total Issues</p>
        </div>
        <div className="bg-gray-100 p-4 rounded-lg">
          <p className="text-3xl font-bold">23</p>
          <p className="text-gray-600">Total Unit Tests</p>
        </div>
      </div>
    </section>

      <section className="mb-12">
        <h2 className="text-2xl font-semibold mb-4">Data Sources</h2>
        <ul className="list-disc list-inside text-green-700">
          <li>
            <a href="https://open.fda.gov/apis/food/enforcement/" target="_blank" rel="noreferrer" className="underline">
              FDA Food Enforcement API
            </a>
          </li>
          <li>
            <a href="https://world.openfoodfacts.org/" target="_blank" rel="noreferrer" className="underline">
              Open Food Facts
            </a>
          </li>
          <li>
            <a href="https://pubchem.ncbi.nlm.nih.gov/docs" target="_blank" rel="noreferrer" className="underline">
              PubChem
            </a>
          </li>
        </ul>
        <p className="text-gray-700">
          Our data was collected using both web scraping and API fetching through Axios. The webscraping was done through python scripts
          from the wikipedia to get all brand information and the Open Food Facts to get pictures for foods. The API was also collected 
          though the FDC Central Foods to get all food, ingredient, and brand information.
        </p>
      </section>

      <section>
            <h2 className="text-2xl font-semibold mb-4">An Interesting Result</h2>
            <p className="text-gray-700">
                Originally, we were going to use the OPEN FOOD FACTS API but it provided very limited data and caused
                us to have to use other multiple sources. So, we moved to the FDC Central Food API and what we did was we
                first filtered by harmful ingredients, and found the foods that contained the harmful ingredients, then
                the brands that sold those foods. The challenge was finding images for each food which we needed to scrape
                wikipedia so we found those images and if an image was not found, then we used a default image. 
            </p>
        </section>

      <section className="mb-12">
        <h2 className="text-2xl font-semibold mb-4">Tools Used</h2>
        <ul className="list-disc list-inside text-gray-700">
          <li>React – frontend framework</li>
          <li>TailwindCSS – styling</li>
          <li>GitLab – version control</li>
          <li>Postman – API testing</li>
        </ul>
      </section>
    </div>
  );
};

export default About;


