import { useEffect, useState } from "react";
import axios from "axios";

export default function Dashboard() {

  const [jobs,setJobs] = useState([]);

  useEffect(()=>{

    loadJobs();

    const interval = setInterval(
      loadJobs,
      5000
    );

    return ()=>clearInterval(interval);

  },[]);

  const loadJobs = async()=>{

    const res = await axios.get(
      "https://api.yourdomain.com/jobs"
    );

    setJobs(res.data);
  }

  return (
    <table>

      <thead>
        <tr>
          <th>Job</th>
          <th>Customer</th>
          <th>Status</th>
        </tr>
      </thead>

      <tbody>

      {jobs.map(job=>(
        <tr key={job.id}>
          <td>{job.job_number}</td>
          <td>{job.customer_name}</td>
          <td>{job.status}</td>
        </tr>
      ))}

      </tbody>

    </table>
  )
}