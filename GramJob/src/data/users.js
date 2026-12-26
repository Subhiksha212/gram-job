// Mock (fake) users for testing Job Seeker, Employer, and Admin / e-Sevai login.
// In a later step, login checks will connect to the Node.js + Express + MongoDB backend.

const mockUsers = [
  {
    id: 'user-seeker-1',
    role: 'jobseeker',
    mobile: '9876543210',
    password: '1234',
    fullName: 'Kumar R',
    village: 'Perur',
    stateId: 'TN',
    districtId: 'tn-cbe',
    education: '10th',
    experience: '1to3',
    skills: ['driving', 'farming'],
  },
  {
    id: 'user-employer-1',
    role: 'employer',
    mobile: '9876543211',
    password: '1234',
    companyName: 'Kaveri Farm Services',
    contactPerson: 'Selvam M',
    village: 'Melur',
    stateId: 'TN',
    districtId: 'tn-mdu',
  },
  {
    id: 'user-admin-1',
    role: 'admin',
    mobile: '9876543212',
    password: '1234',
    fullName: 'Meenakshi S',
    operatorId: 'TN-CBE-104',
    stateId: 'TN',
    districtId: 'tn-cbe',
  },
];

export default mockUsers;
